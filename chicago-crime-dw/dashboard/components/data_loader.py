"""
Centralized Data & Telemetry Loader for the Streamlit Intelligence Platform.
Supports PostgreSQL Batch DW, Citus Distributed DW, ClickHouse Real-Time DW,
and resilient fallback to the curated 497,919-row dataset.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

import pandas as pd
import psycopg2
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.db import (
    check_clickhouse_health,
    check_kafka_health,
    check_postgres_health,
)
from config.settings import (
    BATCH_PG,
    BENCHMARKS_DIR,
    CITUS_PG,
    CURATED_CSV_PATH,
    OUTPUTS_DIR,
)


@st.cache_data(show_spinner="Loading certified Chicago Crime dataset...", ttl=3600)
def load_incident_data() -> Tuple[pd.DataFrame, str]:
    """
    Load analytical incident records.
    Attempts Batch PostgreSQL DW first; falls back cleanly to curated CSV.
    Returns (DataFrame, source_label).
    """
    try:
        conn = psycopg2.connect(**BATCH_PG.to_psycopg2_kwargs(connect_timeout=2))
        sql = """
        SELECT
            year, quarter, month, monthname, dayname, dayofweek, isweekend,
            hour, timeband, crimecategorygroup, primarytype,
            district, communityarea, locationgroup,
            arrestflag, domesticflag, isnightincident, incidentcount
        FROM mart.PublicSafetyAnalyticsMart;
        """
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0].lower() for d in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=cols)
        cur.close()
        conn.close()
        return df, "PostgreSQL 16 Batch DW (mart.PublicSafetyAnalyticsMart)"
    except Exception:
        cols = [
            "year", "quarter", "month", "day_name", "day_of_week", "is_weekend",
            "hour", "time_band", "crime_category_group", "primary_type",
            "district", "community_area", "location_group",
            "arrest_flag", "domestic_flag", "is_night_incident",
            "latitude", "longitude", "has_valid_coordinates",
        ]
        df = pd.read_csv(CURATED_CSV_PATH, usecols=cols, low_memory=False)
        df.columns = [c.replace("_", "") for c in df.columns]
        df["incidentcount"] = 1
        return df, "Curated Dataset Fallback (crimes_curated.csv)"


@st.cache_data(ttl=600)
def load_output_table(rel_path: str) -> pd.DataFrame:
    path = OUTPUTS_DIR / rel_path
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data(ttl=600)
def load_ml_json(filename: str) -> Dict[str, Any]:
    path = OUTPUTS_DIR / "ml_experiments" / filename
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


@st.cache_data(ttl=120)
def load_benchmark_payload() -> Dict[str, Any]:
    path = BENCHMARKS_DIR / "results" / "benchmark_results.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def get_platform_health() -> Dict[str, Dict[str, Any]]:
    """Probe all 3 warehouse architectures without throwing."""
    return {
        "batch": check_postgres_health("batch"),
        "citus": check_postgres_health("citus"),
        "kafka": check_kafka_health(),
        "clickhouse": check_clickhouse_health(),
    }


def execute_olap_sql(sql_pg: str, target: str = "batch") -> Tuple[pd.DataFrame, str]:
    """Execute SQL directly against PostgreSQL Batch or Citus Distributed when online."""
    cfg = BATCH_PG if target == "batch" else CITUS_PG
    conn = psycopg2.connect(**cfg.to_psycopg2_kwargs(connect_timeout=3))
    try:
        with conn.cursor() as cur:
            cur.execute(sql_pg)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
        return pd.DataFrame(rows, columns=cols), f"Live {target.upper()} SQL Execution"
    finally:
        conn.close()
