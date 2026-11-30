"""
PySpark Structured Streaming Consumer for Chicago Crime Historical Replay
1. Subscribes to Kafka topic `chicago-crimes-stream`.
2. Parses JSON payloads with explicit schema & event-time TimestampType.
3. Applies 10-minute event-time watermarking.
4. Computes 15-minute sliding window (1-minute slide) aggregations by District and CrimeCategoryGroup.
5. Writes raw events, sliding-window aggregates, and processing telemetry to ClickHouse via HTTP API.
6. Persists Spark checkpoints for fault-tolerant recovery.
"""

import json
import os
import time
import urllib.request
from typing import Dict, List
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, from_json, sum as spark_sum, to_timestamp, window
from pyspark.sql.types import IntegerType, LongType, StringType, StructField, StructType

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "chicago-crimes-stream")
CH_HOST = os.getenv("CH_HOST", "clickhouse")
CH_HTTP_PORT = os.getenv("CH_HTTP_PORT", "8123")
CH_DB = os.getenv("CH_DB", "chicago_crime_rt")
CHECKPOINT_DIR = os.getenv("SPARK_CHECKPOINT_DIR", "/opt/spark-checkpoints/chicago_crimes")
STATE_FILE = "/opt/spark-state/spark_status.json"

EVENT_SCHEMA = StructType([
    StructField("incident_id", LongType(), False),
    StructField("case_number", StringType(), True),
    StructField("event_timestamp", StringType(), False),
    StructField("district", StringType(), True),
    StructField("community_area", IntegerType(), True),
    StructField("primary_type", StringType(), True),
    StructField("crime_category_group", StringType(), True),
    StructField("location_group", StringType(), True),
    StructField("arrest_flag", IntegerType(), True),
    StructField("domestic_flag", IntegerType(), True),
    StructField("is_night_incident", IntegerType(), True),
    StructField("replay_mode", StringType(), True),
])


def insert_clickhouse_json_each_row(table: str, rows: List[Dict]) -> None:
    """Insert a list of dictionaries into ClickHouse via HTTP JSONEachRow."""
    if not rows:
        return
    url = f"http://{CH_HOST}:{CH_HTTP_PORT}/?query=INSERT+INTO+{CH_DB}.{table}+FORMAT+JSONEachRow"
    payload = "\n".join(json.dumps(r) for r in rows).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as resp:
        resp.read()


def write_spark_state(payload: dict) -> None:
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


def process_raw_batch(batch_df, batch_id: int) -> None:
    t0 = time.perf_counter()
    rows = batch_df.collect()
    if not rows:
        return

    raw_records = []
    hourly_records = []
    cat_records = []

    for r in rows:
        ts_str = r.event_ts.strftime("%Y-%m-%d %H:%M:%S.000")
        date_str = r.event_ts.strftime("%Y-%m-%d")
        hour_int = int(r.event_ts.strftime("%H"))
        raw_records.append({
            "incident_id": int(r.incident_id),
            "case_number": r.case_number or "UNKNOWN",
            "event_timestamp": ts_str,
            "district": r.district or "UNKNOWN",
            "community_area": int(r.community_area) if r.community_area is not None else -1,
            "primary_type": r.primary_type or "UNKNOWN",
            "crime_category_group": r.crime_category_group or "Other Offenses",
            "location_group": r.location_group or "Other/Unknown",
            "arrest_flag": int(r.arrest_flag or 0),
            "domestic_flag": int(r.domestic_flag or 0),
            "is_night_incident": int(r.is_night_incident or 0),
            "replay_mode": r.replay_mode or "HISTORICAL_REPLAY",
        })
        hourly_records.append({
            "event_date": date_str,
            "event_hour": hour_int,
            "district": r.district or "UNKNOWN",
            "incident_count": 1,
            "arrest_count": int(r.arrest_flag or 0),
            "domestic_count": int(r.domestic_flag or 0),
            "night_count": int(r.is_night_incident or 0),
        })
        cat_records.append({
            "event_date": date_str,
            "crime_category_group": r.crime_category_group or "Other Offenses",
            "primary_type": r.primary_type or "UNKNOWN",
            "incident_count": 1,
            "arrest_count": int(r.arrest_flag or 0),
            "domestic_count": int(r.domestic_flag or 0),
        })

    insert_clickhouse_json_each_row("crime_events_raw", raw_records)
    insert_clickhouse_json_each_row("crime_district_hourly_agg", hourly_records)
    insert_clickhouse_json_each_row("crime_category_agg", cat_records)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    eps = round(len(rows) / max(elapsed_ms / 1000.0, 0.001), 2)
    insert_clickhouse_json_each_row("stream_processing_metrics", [{
        "stream_name": "raw_events",
        "batch_id": int(batch_id),
        "batch_rows": len(rows),
        "processing_time_ms": elapsed_ms,
        "ingestion_rate_eps": eps,
    }])
    write_spark_state({
        "status": "ACTIVE",
        "last_batch_id": int(batch_id),
        "last_batch_rows": len(rows),
        "processing_time_ms": elapsed_ms,
        "ingestion_rate_eps": eps,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })


def process_window_batch(batch_df, batch_id: int) -> None:
    rows = batch_df.collect()
    if not rows:
        return
    win_records = []
    for r in rows:
        win_records.append({
            "window_start": r.window.start.strftime("%Y-%m-%d %H:%M:%S"),
            "window_end": r.window.end.strftime("%Y-%m-%d %H:%M:%S"),
            "district": r.district or "UNKNOWN",
            "crime_category_group": r.crime_category_group or "Other Offenses",
            "incident_count": int(r.incident_count),
            "arrest_count": int(r.arrest_count or 0),
            "domestic_count": int(r.domestic_count or 0),
        })
    insert_clickhouse_json_each_row("crime_window_15m_agg", win_records)


def main() -> None:
    spark = (
        SparkSession.builder
        .appName("ChicagoCrimeStreamConsumer")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    kafka_df = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", KAFKA_TOPIC)
        .option("startingOffsets", "latest")
        .option("failOnDataLoss", "false")
        .load()
    )

    parsed_df = (
        kafka_df
        .select(from_json(col("value").cast("string"), EVENT_SCHEMA).alias("data"))
        .select("data.*")
        .withColumn("event_ts", to_timestamp(col("event_timestamp"), "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'"))
        .filter(col("event_ts").isNotNull())
    )

    # Stream 1: Raw events + hourly/category Sink
    raw_query = (
        parsed_df.writeStream
        .foreachBatch(process_raw_batch)
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/raw")
        .trigger(processingTime="3 seconds")
        .start()
    )

    # Stream 2: 15-minute sliding window (1-minute slide) with 10-minute watermark
    windowed_df = (
        parsed_df
        .withWatermark("event_ts", "10 minutes")
        .groupBy(
            window(col("event_ts"), "15 minutes", "1 minute"),
            col("district"),
            col("crime_category_group"),
        )
        .agg(
            count("incident_id").alias("incident_count"),
            spark_sum("arrest_flag").alias("arrest_count"),
            spark_sum("domestic_flag").alias("domestic_count"),
        )
    )

    window_query = (
        windowed_df.writeStream
        .outputMode("update")
        .foreachBatch(process_window_batch)
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/window15m")
        .trigger(processingTime="5 seconds")
        .start()
    )

    write_spark_state({
        "status": "LISTENING",
        "topic": KAFKA_TOPIC,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })

    spark.streams.awaitAnyTermination()


if __name__ == "__main__":
    main()
