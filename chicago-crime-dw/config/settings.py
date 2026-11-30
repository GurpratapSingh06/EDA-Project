"""
Centralized Environment-Variable-Based Configuration.
Loads optional .env file from chicago-crime-dw/ and exposes typed dataclasses
for Batch DW (PostgreSQL 16), Distributed DW (Citus), and Real-Time DW (Kafka/Spark/ClickHouse).
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
RAW_CSV_PATH = DATA_DIR / "raw" / "crimes_2024_2025.csv"
CURATED_CSV_PATH = DATA_DIR / "curated" / "crimes_curated.csv"
OUTPUTS_DIR = BASE_DIR / "outputs"
BENCHMARKS_DIR = BASE_DIR / "benchmarks"
STREAMING_DIR = BASE_DIR / "streaming"
DISTRIBUTED_DIR = BASE_DIR / "distributed"
DOCS_DIR = BASE_DIR / "docs"
ERD_DIR = DOCS_DIR / "erd"


@dataclass(frozen=True)
class PostgresConfig:
    host: str
    port: int
    user: str
    password: str
    dbname: str

    def to_psycopg2_kwargs(self, connect_timeout: int = 3) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "dbname": self.dbname,
            "connect_timeout": connect_timeout,
        }


@dataclass(frozen=True)
class KafkaConfig:
    bootstrap_servers: str
    topic: str


@dataclass(frozen=True)
class ClickHouseConfig:
    host: str
    http_port: int
    native_port: int
    user: str
    password: str
    database: str


BATCH_PG = PostgresConfig(
    host=os.getenv("PG_HOST", "localhost"),
    port=int(os.getenv("PG_PORT", "5432")),
    user=os.getenv("PG_USER", "postgres"),
    password=os.getenv("PG_PASSWORD", "root"),
    dbname=os.getenv("PG_DB", "chicago_crime_dw"),
)

CITUS_PG = PostgresConfig(
    host=os.getenv("CITUS_HOST", "localhost"),
    port=int(os.getenv("CITUS_PORT", "5433")),
    user=os.getenv("CITUS_USER", "postgres"),
    password=os.getenv("CITUS_PASSWORD", "root"),
    dbname=os.getenv("CITUS_DB", "chicago_crime_citus"),
)

KAFKA_CFG = KafkaConfig(
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
    topic=os.getenv("KAFKA_TOPIC", "chicago-crimes-stream"),
)

CLICKHOUSE_CFG = ClickHouseConfig(
    host=os.getenv("CH_HOST", "localhost"),
    http_port=int(os.getenv("CH_HTTP_PORT", "8123")),
    native_port=int(os.getenv("CH_NATIVE_PORT", "9000")),
    user=os.getenv("CH_USER", "default"),
    password=os.getenv("CH_PASSWORD", ""),
    database=os.getenv("CH_DB", "chicago_crime_rt"),
)
