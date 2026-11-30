"""
Citus Distributed Data Warehouse Loader
1. Registers Citus coordinator & worker nodes idempotently.
2. Executes Citus distributed DDL (reference dimensions + sharded fact tables).
3. Loads all 497,919 curated Chicago crime records via fast PostgreSQL COPY.
"""

import datetime
import io
import json
import sys
import time
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import CITUS_PG, CURATED_CSV_PATH, DISTRIBUTED_DIR


def register_citus_cluster(conn) -> None:
    """Register coordinator and 2 worker nodes with Citus metadata."""
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS citus;")
        cur.execute("CREATE SCHEMA IF NOT EXISTS citus_dw;")
        cur.execute("CREATE SCHEMA IF NOT EXISTS citus_mart;")
        cur.execute("SELECT citus_set_coordinator_host('citus_coordinator', 5432);")
        for worker in ("citus_worker_1", "citus_worker_2"):
            cur.execute(
                "SELECT 1 FROM pg_dist_node WHERE nodename = %s AND nodeport = 5432;",
                (worker,),
            )
            if not cur.fetchone():
                cur.execute("SELECT citus_add_node(%s, 5432);", (worker,))
        conn.commit()
        cur.execute("SELECT node_name, node_port FROM citus_get_active_worker_nodes();")
        workers = cur.fetchall()
        print(f"Active Citus workers ({len(workers)}): {workers}")


def load_citus_warehouse() -> dict:
    """Initialize Citus distributed schema and load all curated records."""
    t0 = time.perf_counter()
    conn = psycopg2.connect(**CITUS_PG.to_psycopg2_kwargs(connect_timeout=5))
    register_citus_cluster(conn)

    ddl_path = DISTRIBUTED_DIR / "sql" / "02_citus_tables.sql"
    with open(ddl_path, "r", encoding="utf-8") as f:
        ddl_sql = f.read()
    with conn.cursor() as cur:
        for stmt in ddl_sql.split(";"):
            clean = stmt.strip()
            if clean:
                cur.execute(clean + ";")
    conn.commit()
    print("Executed Citus distributed DDL (reference + distributed tables).")

    # Populate DimDate
    start_date, end_date = datetime.date(2024, 1, 1), datetime.date(2025, 12, 31)
    date_rows = [(-1, datetime.date(1900, 1, 1), -1, "Unknown", -1, -1, -1, "Unknown", -1, -1, 0)]
    d = start_date
    while d <= end_date:
        dow = d.isoweekday()
        date_rows.append((
            int(d.strftime("%Y%m%d")), d, d.day, d.strftime("%A"), dow,
            d.isocalendar()[1], d.month, d.strftime("%B"), (d.month - 1) // 3 + 1,
            d.year, 1 if dow in (6, 7) else 0,
        ))
        d += datetime.timedelta(days=1)
    with conn.cursor() as cur:
        execute_values(
            cur,
            "INSERT INTO citus_dw.DimDate VALUES %s ON CONFLICT (DateKey) DO NOTHING;",
            date_rows,
        )

    # Populate DimTime
    time_rows = [(-1, -1, -1, "Unknown")]
    for h in range(24):
        tb = (
            "Night" if h in (21, 22, 23, 0, 1, 2, 3, 4)
            else "Morning" if h in (5, 6, 7, 8, 9, 10, 11)
            else "Afternoon" if h in (12, 13, 14, 15, 16)
            else "Evening"
        )
        for m in range(60):
            time_rows.append((h * 100 + m, h, m, tb))
    with conn.cursor() as cur:
        execute_values(
            cur,
            "INSERT INTO citus_dw.DimTime VALUES %s ON CONFLICT (TimeKey) DO NOTHING;",
            time_rows,
        )

    # Populate DimIncidentContext
    ctx_rows = [
        (-1, -1, -1, -1, "Unknown", "Unknown", "Unknown"),
        (1, 0, 0, 0, "No Arrest", "Non-Domestic", "Day Incident"),
        (2, 1, 0, 0, "Arrest Made", "Non-Domestic", "Day Incident"),
        (3, 0, 1, 0, "No Arrest", "Domestic Related", "Day Incident"),
        (4, 1, 1, 0, "Arrest Made", "Domestic Related", "Day Incident"),
        (5, 0, 0, 1, "No Arrest", "Non-Domestic", "Night Incident"),
        (6, 1, 0, 1, "Arrest Made", "Non-Domestic", "Night Incident"),
        (7, 0, 1, 1, "No Arrest", "Domestic Related", "Night Incident"),
        (8, 1, 1, 1, "Arrest Made", "Domestic Related", "Night Incident"),
    ]
    with conn.cursor() as cur:
        execute_values(
            cur,
            "INSERT INTO citus_dw.DimIncidentContext VALUES %s ON CONFLICT (ContextKey) DO NOTHING;",
            ctx_rows,
        )
    conn.commit()

    # Load curated dataset
    print(f"Reading curated dataset from {CURATED_CSV_PATH}...")
    df = pd.read_csv(CURATED_CSV_PATH, low_memory=False)
    df["date_dt"] = pd.to_datetime(df["date"])
    df["date_key"] = df["date_dt"].dt.strftime("%Y%m%d").astype(int)
    df["time_key"] = df["hour"].astype(int) * 100 + df["minute"].astype(int)
    df["context_key"] = (
        1
        + df["arrest_flag"].astype(int) * 1
        + df["domestic_flag"].astype(int) * 2
        + df["is_night_incident"].astype(int) * 4
    )

    # DimCrimeType
    ct_cols = ["iucr", "primary_type", "description", "fbi_code", "crime_category_group"]
    ct_df = df[ct_cols].fillna("UNKNOWN").drop_duplicates().reset_index(drop=True)
    ct_df["crimetypekey"] = ct_df.index + 1
    ct_rows = [(-1, "UNKNOWN", "UNKNOWN", "UNKNOWN OFFENSE", "UNKNOWN", "Other Offenses")] + [
        (int(r.crimetypekey), str(r.iucr)[:10], str(r.primary_type)[:60], str(r.description)[:100], str(r.fbi_code)[:10], str(r.crime_category_group)[:40])
        for r in ct_df.itertuples(index=False)
    ]
    with conn.cursor() as cur:
        execute_values(cur, "INSERT INTO citus_dw.DimCrimeType VALUES %s ON CONFLICT DO NOTHING;", ct_rows)
    conn.commit()

    # DimLocation
    loc_cols = [
        "district", "beat", "ward", "community_area",
        "location_description", "location_group", "latitude_band", "longitude_band",
    ]
    df["district_str"] = df["district"].fillna("UNKNOWN").astype(str).str.zfill(3).str[:10]
    df["beat_str"] = df["beat"].fillna("UNKNOWN").astype(str).str[:10]
    df["ward_int"] = pd.to_numeric(df["ward"], errors="coerce").fillna(-1).astype(int)
    df["ca_int"] = pd.to_numeric(df["community_area"], errors="coerce").fillna(-1).astype(int)
    df["loc_desc_str"] = df["location_description"].fillna("UNKNOWN LOCATION").astype(str).str[:100]
    df["loc_grp_str"] = df["location_group"].fillna("Other/Unknown").astype(str).str[:40]
    df["lat_band_str"] = df["latitude_band"].fillna("Unknown").astype(str).str[:40]
    df["lon_band_str"] = df["longitude_band"].fillna("Unknown").astype(str).str[:40]

    loc_key_cols = ["district_str", "beat_str", "ward_int", "ca_int", "loc_desc_str", "loc_grp_str", "lat_band_str", "lon_band_str"]
    loc_df = df[loc_key_cols].drop_duplicates().reset_index(drop=True)
    loc_df["locationkey"] = loc_df.index + 1
    loc_rows = [(-1, "UNKNOWN", "UNKNOWN", -1, -1, "UNKNOWN LOCATION", "Other/Unknown", "Unknown", "Unknown")] + [
        (int(r.locationkey), r.district_str, r.beat_str, int(r.ward_int), int(r.ca_int), r.loc_desc_str, r.loc_grp_str, r.lat_band_str, r.lon_band_str)
        for r in loc_df.itertuples(index=False)
    ]
    with conn.cursor() as cur:
        execute_values(cur, "INSERT INTO citus_dw.DimLocation VALUES %s ON CONFLICT DO NOTHING;", loc_rows, page_size=2000)
    conn.commit()

    # Map surrogate keys
    df_merged = df.merge(
        ct_df,
        on=["iucr", "primary_type", "description", "fbi_code", "crime_category_group"],
        how="left",
    ).merge(
        loc_df,
        on=loc_key_cols,
        how="left",
    )
    df_merged["crimetypekey"] = df_merged["crimetypekey"].fillna(-1).astype(int)
    df_merged["locationkey"] = df_merged["locationkey"].fillna(-1).astype(int)

    # COPY FactCrimeIncident into distributed Citus shards
    fact_df = pd.DataFrame({
        "incidentid": df_merged["id"].astype("int64"),
        "casenumber": df_merged["case_number"].fillna("UNKNOWN").astype(str).str[:20],
        "datekey": df_merged["date_key"].astype(int),
        "timekey": df_merged["time_key"].astype(int),
        "crimetypekey": df_merged["crimetypekey"].astype(int),
        "locationkey": df_merged["locationkey"].astype(int),
        "contextkey": df_merged["context_key"].astype(int),
        "incidentcount": 1,
        "arrestcount": df_merged["arrest_flag"].astype(int),
        "domesticcount": df_merged["domestic_flag"].astype(int),
        "nightcount": df_merged["is_night_incident"].astype(int),
    })

    buf = io.StringIO()
    fact_df.to_csv(buf, index=False, header=False)
    buf.seek(0)
    col_list = ", ".join(fact_df.columns)
    with conn.cursor() as cur:
        cur.copy_expert(
            f"COPY citus_dw.factcrimeincident ({col_list}) FROM STDIN WITH (FORMAT CSV);",
            buf,
        )
    conn.commit()

    # Populate distributed FactAreaDailyPublicSafety via SQL aggregation
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO citus_dw.FactAreaDailyPublicSafety
            (DateKey, CommunityArea, TotalIncidentCount, TotalArrestCount, TotalDomesticCount,
             TotalNightCount, DistinctCrimeTypes, ArrestRate, DomesticRate)
            SELECT
                f.DateKey,
                l.CommunityArea,
                SUM(f.IncidentCount),
                SUM(f.ArrestCount),
                SUM(f.DomesticCount),
                SUM(f.NightCount),
                COUNT(DISTINCT f.CrimeTypeKey),
                ROUND((SUM(f.ArrestCount)::NUMERIC / NULLIF(SUM(f.IncidentCount), 0)) * 100.0, 2),
                ROUND((SUM(f.DomesticCount)::NUMERIC / NULLIF(SUM(f.IncidentCount), 0)) * 100.0, 2)
            FROM citus_dw.FactCrimeIncident f
            JOIN citus_dw.DimLocation l ON f.LocationKey = l.LocationKey
            WHERE l.CommunityArea > 0
            GROUP BY f.DateKey, l.CommunityArea;
        """)
    conn.commit()
    elapsed = round(time.perf_counter() - t0, 2)
    conn.close()

    summary = {
        "rows_loaded": int(len(fact_df)),
        "ingestion_seconds": elapsed,
        "throughput_rows_per_sec": round(len(fact_df) / elapsed, 1),
    }
    print(f"Citus Distributed Load Complete: {summary}")
    return summary


if __name__ == "__main__":
    load_citus_warehouse()
