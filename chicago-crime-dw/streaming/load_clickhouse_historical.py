"""
ClickHouse Historical Analytical Table Bulk Loader
Loads all 497,919 curated Chicago crime records into:
  - chicago_crime_rt.crime_incidents_historical (MergeTree)
  - chicago_crime_rt.crime_area_daily_historical (SummingMergeTree)

Keeps existing Kafka/Spark streaming tables (crime_events_raw, crime_window_15m_agg, etc.)
completely separate and intact.
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.db import get_clickhouse_client
from config.settings import BENCHMARKS_DIR, CLICKHOUSE_CFG, CURATED_CSV_PATH

DDL_HISTORICAL = [
    f"DROP TABLE IF EXISTS {CLICKHOUSE_CFG.database}.crime_incidents_historical",
    f"DROP TABLE IF EXISTS {CLICKHOUSE_CFG.database}.crime_area_daily_historical",
    f"""
    CREATE TABLE {CLICKHOUSE_CFG.database}.crime_incidents_historical (
        incident_id UInt64,
        case_number String,
        event_timestamp DateTime('UTC'),
        event_date Date,
        year UInt16,
        quarter UInt8,
        month UInt8,
        event_hour UInt8,
        district LowCardinality(String),
        community_area Int16,
        primary_type LowCardinality(String),
        crime_category_group LowCardinality(String),
        location_group LowCardinality(String),
        arrest_flag UInt8,
        domestic_flag UInt8,
        is_night_incident UInt8,
        source_tag LowCardinality(String) DEFAULT 'HISTORICAL_BULK'
    )
    ENGINE = MergeTree()
    ORDER BY (year, month, district, primary_type, incident_id)
    """,
    f"""
    CREATE TABLE {CLICKHOUSE_CFG.database}.crime_area_daily_historical (
        event_date Date,
        community_area Int16,
        total_incidents UInt64,
        total_arrests UInt64,
        total_domestic UInt64
    )
    ENGINE = SummingMergeTree()
    ORDER BY (community_area, event_date)
    """,
]


def load_clickhouse_historical() -> dict:
    t0 = time.perf_counter()
    client = get_clickhouse_client(connect_timeout=10)
    for stmt in DDL_HISTORICAL:
        client.command(stmt)

    cols = [
        "id", "case_number", "date", "year", "quarter", "month", "hour",
        "district", "community_area", "primary_type", "crime_category_group",
        "location_group", "arrest_flag", "domestic_flag", "is_night_incident",
    ]
    df = pd.read_csv(CURATED_CSV_PATH, usecols=cols, low_memory=False)
    dt = pd.to_datetime(df["date"])

    insert_df = pd.DataFrame({
        "incident_id": df["id"].astype("uint64"),
        "case_number": df["case_number"].fillna("UNKNOWN").astype(str),
        "event_timestamp": dt,
        "event_date": dt.dt.date,
        "year": df["year"].astype("uint16"),
        "quarter": df["quarter"].astype("uint8"),
        "month": df["month"].astype("uint8"),
        "event_hour": df["hour"].astype("uint8"),
        "district": df["district"].fillna("UNKNOWN").astype(str).str.zfill(3),
        "community_area": pd.to_numeric(df["community_area"], errors="coerce").fillna(-1).astype("int16"),
        "primary_type": df["primary_type"].fillna("UNKNOWN").astype(str),
        "crime_category_group": df["crime_category_group"].fillna("Other Offenses").astype(str),
        "location_group": df["location_group"].fillna("Other/Unknown").astype(str),
        "arrest_flag": df["arrest_flag"].astype("uint8"),
        "domestic_flag": df["domestic_flag"].astype("uint8"),
        "is_night_incident": df["is_night_incident"].astype("uint8"),
        "source_tag": "HISTORICAL_BULK",
    })

    # Insert in 100k chunks for memory efficiency
    chunk_size = 100_000
    for start in range(0, len(insert_df), chunk_size):
        client.insert_df(
            f"{CLICKHOUSE_CFG.database}.crime_incidents_historical",
            insert_df.iloc[start:start + chunk_size],
        )

    client.command(f"""
        INSERT INTO {CLICKHOUSE_CFG.database}.crime_area_daily_historical
        SELECT
            event_date,
            community_area,
            count() AS total_incidents,
            sum(arrest_flag) AS total_arrests,
            sum(domestic_flag) AS total_domestic
        FROM {CLICKHOUSE_CFG.database}.crime_incidents_historical
        WHERE community_area > 0
        GROUP BY event_date, community_area
    """)

    elapsed = round(time.perf_counter() - t0, 2)
    row_cnt = int(client.command(f"SELECT count() FROM {CLICKHOUSE_CFG.database}.crime_incidents_historical"))
    arr_cnt = int(client.command(f"SELECT sum(arrest_flag) FROM {CLICKHOUSE_CFG.database}.crime_incidents_historical"))
    dom_cnt = int(client.command(f"SELECT sum(domestic_flag) FROM {CLICKHOUSE_CFG.database}.crime_incidents_historical"))
    night_cnt = int(client.command(f"SELECT sum(is_night_incident) FROM {CLICKHOUSE_CFG.database}.crime_incidents_historical"))
    size_bytes = int(client.command(f"""
        SELECT sum(bytes_on_disk)
        FROM system.parts
        WHERE database = '{CLICKHOUSE_CFG.database}'
          AND table IN ('crime_incidents_historical', 'crime_area_daily_historical')
          AND active = 1
    """))

    summary = {
        "rows_loaded": row_cnt,
        "arrests": arr_cnt,
        "domestic": dom_cnt,
        "night": night_cnt,
        "ingestion_seconds": elapsed,
        "throughput_rows_per_sec": round(row_cnt / elapsed, 1),
        "disk_size_mb": round(size_bytes / (1024 * 1024), 2),
    }
    out_path = BENCHMARKS_DIR / "results" / "clickhouse_historical_load.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"ClickHouse Historical Load Complete: {summary}")
    return summary


if __name__ == "__main__":
    load_clickhouse_historical()
