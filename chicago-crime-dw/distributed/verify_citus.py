"""
Citus Distributed Execution Verification Script
Confirms worker registration, shard placement across workers,
and real distributed query plan execution via EXPLAIN.
"""

import json
import sys
from pathlib import Path
import psycopg2

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import CITUS_PG


def verify_citus() -> dict:
    conn = psycopg2.connect(**CITUS_PG.to_psycopg2_kwargs(connect_timeout=5))
    result = {}
    with conn.cursor() as cur:
        cur.execute("SELECT node_name, node_port FROM citus_get_active_worker_nodes();")
        result["workers"] = [{"node": r[0], "port": r[1], "active": True} for r in cur.fetchall()]

        cur.execute("""
            SELECT table_name::text, nodename, COUNT(*)
            FROM citus_shards
            GROUP BY table_name, nodename
            ORDER BY 1, 2;
        """)
        result["shards"] = [{"table": r[0], "node": r[1], "shard_count": r[2]} for r in cur.fetchall()]

        cur.execute("SELECT COUNT(*) FROM citus_dw.FactCrimeIncident;")
        result["fact_rows"] = int(cur.fetchone()[0])

        cur.execute("""
            EXPLAIN (COSTS OFF)
            SELECT l.District, COUNT(f.IncidentID)
            FROM citus_dw.FactCrimeIncident f
            JOIN citus_dw.DimLocation l ON f.LocationKey = l.LocationKey
            GROUP BY l.District;
        """)
        result["explain_plan"] = [row[0] for row in cur.fetchall()]
    conn.close()
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    verify_citus()
