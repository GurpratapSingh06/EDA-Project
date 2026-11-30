"""
Centralized Database & Service Connection Manager.
Provides pooled PostgreSQL/Citus connections, ClickHouse client factories,
and non-blocking health checks for all three warehouse architectures.
"""

import logging
import socket
import time
from contextlib import contextmanager
from typing import Any, Dict, Optional

import psycopg2
from psycopg2.pool import SimpleConnectionPool

from config.settings import BATCH_PG, CITUS_PG, CLICKHOUSE_CFG, KAFKA_CFG, PostgresConfig

logger = logging.getLogger(__name__)

_POOLS: Dict[str, SimpleConnectionPool] = {}


def get_pg_pool(key: str, cfg: PostgresConfig) -> SimpleConnectionPool:
    """Lazily initialize and return a SimpleConnectionPool for a Postgres/Citus target."""
    pool = _POOLS.get(key)
    if pool is None or pool.closed:
        pool = SimpleConnectionPool(
            minconn=1,
            maxconn=5,
            **cfg.to_psycopg2_kwargs(connect_timeout=3),
        )
        _POOLS[key] = pool
    return pool


@contextmanager
def pg_connection(target: str = "batch"):
    """Context manager yielding a pooled connection for 'batch' or 'citus'."""
    cfg = BATCH_PG if target == "batch" else CITUS_PG
    pool = get_pg_pool(target, cfg)
    conn = pool.getconn()
    try:
        yield conn
    finally:
        if conn and not conn.closed:
            pool.putconn(conn)


def check_postgres_health(target: str = "batch") -> Dict[str, Any]:
    """Check connectivity, version, and row counts for Batch PG or Citus Coordinator."""
    cfg = BATCH_PG if target == "batch" else CITUS_PG
    t0 = time.perf_counter()
    try:
        conn = psycopg2.connect(**cfg.to_psycopg2_kwargs(connect_timeout=2))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        details: Dict[str, Any] = {"host": cfg.host, "port": cfg.port, "database": cfg.dbname}
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            details["version"] = cur.fetchone()[0].split(",")[0]
            cur.execute("SELECT pg_database_size(%s);", (cfg.dbname,))
            details["db_size_mb"] = round(cur.fetchone()[0] / (1024 * 1024), 2)
            if target == "citus":
                cur.execute(
                    "SELECT COUNT(*) FROM pg_extension WHERE extname = 'citus';"
                )
                has_citus = cur.fetchone()[0] > 0
                details["citus_enabled"] = has_citus
                if has_citus:
                    cur.execute(
                        "SELECT node_name, node_port FROM citus_get_active_worker_nodes();"
                    )
                    workers = cur.fetchall()
                    details["active_workers"] = len(workers)
                    details["workers"] = [
                        {"node": w[0], "port": w[1], "active": True} for w in workers
                    ]
                    cur.execute(
                        "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
                        "WHERE table_schema='citus_dw' AND table_name='factcrimeincident');"
                    )
                    if cur.fetchone()[0]:
                        cur.execute("SELECT COUNT(*) FROM citus_dw.FactCrimeIncident;")
                        details["fact_rows"] = int(cur.fetchone()[0])
            else:
                cur.execute(
                    "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
                    "WHERE table_schema='dw' AND table_name='factcrimeincident');"
                )
                if cur.fetchone()[0]:
                    cur.execute("SELECT COUNT(*) FROM dw.FactCrimeIncident;")
                    details["fact_rows"] = int(cur.fetchone()[0])
        conn.close()
        return {
            "connected": True,
            "status": "ONLINE",
            "latency_ms": latency_ms,
            "error": None,
            "details": details,
        }
    except Exception as exc:
        return {
            "connected": False,
            "status": "OFFLINE",
            "latency_ms": None,
            "error": str(exc).strip(),
            "details": {"host": cfg.host, "port": cfg.port, "database": cfg.dbname},
        }


def get_clickhouse_client(connect_timeout: int = 2):
    """Return a clickhouse_connect client instance."""
    import clickhouse_connect

    return clickhouse_connect.get_client(
        host=CLICKHOUSE_CFG.host,
        port=CLICKHOUSE_CFG.http_port,
        username=CLICKHOUSE_CFG.user,
        password=CLICKHOUSE_CFG.password,
        database=CLICKHOUSE_CFG.database,
        connect_timeout=connect_timeout,
    )


def check_clickhouse_health() -> Dict[str, Any]:
    """Check ClickHouse HTTP connectivity and streaming table row counts."""
    t0 = time.perf_counter()
    try:
        client = get_clickhouse_client(connect_timeout=2)
        ver = client.command("SELECT version()")
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        details: Dict[str, Any] = {
            "host": CLICKHOUSE_CFG.host,
            "port": CLICKHOUSE_CFG.http_port,
            "database": CLICKHOUSE_CFG.database,
            "version": str(ver),
        }
        try:
            raw_cnt = client.command(
                f"SELECT count() FROM {CLICKHOUSE_CFG.database}.crime_events_raw"
            )
            win_cnt = client.command(
                f"SELECT count() FROM {CLICKHOUSE_CFG.database}.crime_window_15m_agg"
            )
            details["raw_events"] = int(raw_cnt)
            details["window_aggs"] = int(win_cnt)
        except Exception:
            details["raw_events"] = 0
            details["window_aggs"] = 0
        return {
            "connected": True,
            "status": "ONLINE",
            "latency_ms": latency_ms,
            "error": None,
            "details": details,
        }
    except Exception as exc:
        return {
            "connected": False,
            "status": "OFFLINE",
            "latency_ms": None,
            "error": str(exc).strip(),
            "details": {
                "host": CLICKHOUSE_CFG.host,
                "port": CLICKHOUSE_CFG.http_port,
                "database": CLICKHOUSE_CFG.database,
            },
        }


def check_kafka_health() -> Dict[str, Any]:
    """Check TCP/metadata reachability of Apache Kafka broker."""
    host_port = KAFKA_CFG.bootstrap_servers.split(",")[0].strip()
    host, _, port_str = host_port.partition(":")
    port = int(port_str or "9092")
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=1.5):
            pass
        from kafka import KafkaAdminClient

        admin = KafkaAdminClient(
            bootstrap_servers=KAFKA_CFG.bootstrap_servers,
            request_timeout_ms=2000,
        )
        topics = admin.list_topics()
        admin.close()
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "connected": True,
            "status": "ONLINE",
            "latency_ms": latency_ms,
            "error": None,
            "details": {
                "bootstrap_servers": KAFKA_CFG.bootstrap_servers,
                "topic": KAFKA_CFG.topic,
                "topic_exists": KAFKA_CFG.topic in topics,
            },
        }
    except Exception as exc:
        return {
            "connected": False,
            "status": "OFFLINE",
            "latency_ms": None,
            "error": str(exc).strip(),
            "details": {
                "bootstrap_servers": KAFKA_CFG.bootstrap_servers,
                "topic": KAFKA_CFG.topic,
            },
        }
