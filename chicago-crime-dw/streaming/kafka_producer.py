"""
Historical Crime Event Replay Kafka Producer
Reads curated Chicago crime records chronologically, serializes them as JSON,
and publishes to Kafka topic `chicago-crimes-stream` with configurable replay speed,
batch limits, error handling, and graceful shutdown.

NOTE: This replays historical 2024-2025 Chicago crime records to simulate
streaming ingestion; it is NOT a live Chicago Police Department CAD feed.
"""

import argparse
import json
import logging
import signal
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import CURATED_CSV_PATH, KAFKA_CFG, STREAMING_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("kafka_producer")

_STOP_REQUESTED = False


def _handle_signal(signum, frame):
    global _STOP_REQUESTED
    logger.info("Received signal %s; initiating graceful shutdown...", signum)
    _STOP_REQUESTED = True


signal.signal(signal.SIGINT, _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


def write_status(state_path: Path, payload: dict) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = state_path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    tmp_path.replace(state_path)


def ensure_topic_exists(bootstrap_servers: str, topic: str) -> None:
    from kafka import KafkaAdminClient
    from kafka.admin import NewTopic
    from kafka.errors import TopicAlreadyExistsError

    admin = KafkaAdminClient(bootstrap_servers=bootstrap_servers, request_timeout_ms=5000)
    try:
        if topic not in admin.list_topics():
            admin.create_topics([NewTopic(name=topic, num_partitions=3, replication_factor=1)])
            logger.info("Created Kafka topic '%s' with 3 partitions.", topic)
    except TopicAlreadyExistsError:
        pass
    finally:
        admin.close()


def run_producer(speed_eps: float = 100.0, limit: int = 5000, batch_size: int = 100) -> dict:
    from kafka import KafkaProducer

    state_path = STREAMING_DIR / "state" / "producer_status.json"
    t_start = time.perf_counter()

    write_status(state_path, {
        "status": "STARTING",
        "replay_mode": "HISTORICAL_REPLAY",
        "topic": KAFKA_CFG.topic,
        "target_rate_eps": speed_eps,
        "limit": limit,
        "produced_count": 0,
        "error": None,
    })

    try:
        ensure_topic_exists(KAFKA_CFG.bootstrap_servers, KAFKA_CFG.topic)
        producer = KafkaProducer(
            bootstrap_servers=KAFKA_CFG.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            key_serializer=lambda k: str(k).encode("utf-8"),
            acks="all",
            retries=3,
            linger_ms=20,
        )
    except Exception as exc:
        logger.error("Kafka connection failed: %s", exc)
        err_status = {
            "status": "ERROR",
            "replay_mode": "HISTORICAL_REPLAY",
            "topic": KAFKA_CFG.topic,
            "produced_count": 0,
            "error": str(exc),
        }
        write_status(state_path, err_status)
        return err_status

    cols = [
        "id", "case_number", "date", "district", "community_area",
        "primary_type", "crime_category_group", "location_group",
        "arrest_flag", "domestic_flag", "is_night_incident",
    ]
    df = pd.read_csv(CURATED_CSV_PATH, usecols=cols, nrows=limit if limit > 0 else None, low_memory=False)
    df = df.sort_values("date").reset_index(drop=True)

    produced = 0
    errors = 0
    last_event_ts = None

    try:
        for row in df.itertuples(index=False):
            if _STOP_REQUESTED:
                break

            event_ts = pd.to_datetime(row.date).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            district = str(row.district).zfill(3) if pd.notna(row.district) else "UNKNOWN"
            ca = int(row.community_area) if pd.notna(row.community_area) else -1
            payload = {
                "incident_id": int(row.id),
                "case_number": str(row.case_number),
                "event_timestamp": event_ts,
                "district": district,
                "community_area": ca,
                "primary_type": str(row.primary_type),
                "crime_category_group": str(row.crime_category_group),
                "location_group": str(row.location_group),
                "arrest_flag": int(row.arrest_flag),
                "domestic_flag": int(row.domestic_flag),
                "is_night_incident": int(row.is_night_incident),
                "replay_mode": "HISTORICAL_REPLAY",
            }
            producer.send(KAFKA_CFG.topic, key=district, value=payload)
            produced += 1
            last_event_ts = event_ts

            if produced % batch_size == 0:
                producer.flush()
                elapsed = max(time.perf_counter() - t_start, 0.001)
                write_status(state_path, {
                    "status": "RUNNING",
                    "replay_mode": "HISTORICAL_REPLAY",
                    "topic": KAFKA_CFG.topic,
                    "target_rate_eps": speed_eps,
                    "actual_rate_eps": round(produced / elapsed, 2),
                    "produced_count": produced,
                    "errors": errors,
                    "last_event_ts": last_event_ts,
                    "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                })

            if speed_eps > 0:
                time.sleep(1.0 / speed_eps)

        producer.flush()
    except Exception as exc:
        errors += 1
        logger.exception("Error during Kafka replay: %s", exc)
    finally:
        producer.close(timeout=5)

    elapsed = max(time.perf_counter() - t_start, 0.001)
    final_status = {
        "status": "STOPPED" if _STOP_REQUESTED else "COMPLETED",
        "replay_mode": "HISTORICAL_REPLAY",
        "topic": KAFKA_CFG.topic,
        "target_rate_eps": speed_eps,
        "actual_rate_eps": round(produced / elapsed, 2),
        "produced_count": produced,
        "errors": errors,
        "elapsed_seconds": round(elapsed, 2),
        "last_event_ts": last_event_ts,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    write_status(state_path, final_status)
    logger.info("Producer finished: %s", final_status)
    return final_status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chicago Crime Historical Event Replay Kafka Producer")
    parser.add_argument("--speed", type=float, default=100.0, help="Replay rate in events/sec (0 = max speed)")
    parser.add_argument("--limit", type=int, default=5000, help="Maximum records to replay (0 = all)")
    args = parser.parse_args()
    run_producer(speed_eps=args.speed, limit=args.limit)
