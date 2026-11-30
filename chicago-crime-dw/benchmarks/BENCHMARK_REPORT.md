# Comparative Warehouse Performance Benchmark Report (Fair 497,919-Row Evaluation)

- **Generated (UTC):** 2026-11-30T20:35:09Z
- **Host OS:** Windows-11-10.0.26200-SP0
- **Hardware:** 12 Logical CPUs | 7.68 GB RAM (0.28 GB available)
- **Methodology:** 1 untimed warm-up + 5 timed iterations per query across identical **497,919** curated records.

## Part A — Historical Analytical Performance Comparison (497,919 Records Across All 3 Engines)

### 1. Ingestion & Storage Comparison
| Architecture | Verified Rows | Bulk Load Time | Storage Footprint |
| :--- | ---: | ---: | ---: |
| Batch DW (PostgreSQL 16) | 497,919 | 95.92 s (480k init) + 9.57 s (17.6k delta) | 283.29 MB |
| Distributed DW (Citus 12.1) | 497,919 | 37.44 s (13,299 rows/s) | 14.66 MB (coord) |
| ClickHouse Historical DW | 497,919 | 11.64 s (42776.5 rows/s) | 9.2 MB (compressed) |

### 2. Query Latency Comparison (Q1–Q7)
| Architecture | Query | Status | Rows | Mean (ms) | Median (ms) | Min (ms) | Max (ms) | P95 (ms) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Batch DW (PostgreSQL 16) | Q1: Total Incidents by Year & Month | **MEASURED** | 497,919 | 66.00 | 65.63 | 61.38 | 70.95 | 70.08 |
| Batch DW (PostgreSQL 16) | Q2: Crime Counts by District | **MEASURED** | 497,919 | 97.52 | 91.62 | 76.82 | 142.88 | 133.12 |
| Batch DW (PostgreSQL 16) | Q3: Crime Category Distribution | **MEASURED** | 497,919 | 75.49 | 73.38 | 65.90 | 85.58 | 84.81 |
| Batch DW (PostgreSQL 16) | Q4: Arrest Rates by Crime Type | **MEASURED** | 497,919 | 76.17 | 73.81 | 67.55 | 88.48 | 86.97 |
| Batch DW (PostgreSQL 16) | Q5: Community Area Daily Aggregation | **MEASURED** | 497,919 | 10.85 | 11.00 | 9.86 | 11.81 | 11.70 |
| Batch DW (PostgreSQL 16) | Q6: Hourly Crime Distribution | **MEASURED** | 497,919 | 57.92 | 54.71 | 52.53 | 65.40 | 64.82 |
| Batch DW (PostgreSQL 16) | Q7: District-Level Temporal Aggregation | **MEASURED** | 497,919 | 89.94 | 89.83 | 84.63 | 94.11 | 93.65 |
| Distributed DW (Citus + PostgreSQL) | Q1: Total Incidents by Year & Month | **MEASURED** | 497,919 | 32.24 | 31.21 | 29.69 | 35.30 | 35.01 |
| Distributed DW (Citus + PostgreSQL) | Q2: Crime Counts by District | **MEASURED** | 497,919 | 210.64 | 212.09 | 152.47 | 293.95 | 283.26 |
| Distributed DW (Citus + PostgreSQL) | Q3: Crime Category Distribution | **MEASURED** | 497,919 | 165.57 | 166.88 | 116.19 | 230.94 | 218.31 |
| Distributed DW (Citus + PostgreSQL) | Q4: Arrest Rates by Crime Type | **MEASURED** | 497,919 | 125.79 | 117.16 | 102.55 | 150.44 | 148.83 |
| Distributed DW (Citus + PostgreSQL) | Q5: Community Area Daily Aggregation | **MEASURED** | 497,919 | 8.37 | 7.54 | 6.83 | 10.67 | 10.47 |
| Distributed DW (Citus + PostgreSQL) | Q6: Hourly Crime Distribution | **MEASURED** | 497,919 | 89.66 | 91.30 | 80.57 | 94.37 | 94.37 |
| Distributed DW (Citus + PostgreSQL) | Q7: District-Level Temporal Aggregation | **MEASURED** | 497,919 | 198.87 | 177.01 | 167.15 | 300.19 | 276.70 |
| ClickHouse Historical DW (497,919) | Q1: Total Incidents by Year & Month | **MEASURED** | 497,919 | 60.65 | 65.17 | 33.10 | 78.17 | 75.85 |
| ClickHouse Historical DW (497,919) | Q2: Crime Counts by District | **MEASURED** | 497,919 | 65.61 | 66.49 | 58.68 | 70.08 | 69.41 |
| ClickHouse Historical DW (497,919) | Q3: Crime Category Distribution | **MEASURED** | 497,919 | 57.35 | 58.16 | 53.60 | 60.94 | 60.48 |
| ClickHouse Historical DW (497,919) | Q4: Arrest Rates by Crime Type | **MEASURED** | 497,919 | 67.88 | 71.16 | 57.18 | 72.99 | 72.81 |
| ClickHouse Historical DW (497,919) | Q5: Community Area Daily Aggregation | **MEASURED** | 497,919 | 86.73 | 56.92 | 9.81 | 296.52 | 248.74 |
| ClickHouse Historical DW (497,919) | Q6: Hourly Crime Distribution | **MEASURED** | 497,919 | 56.89 | 57.67 | 54.64 | 58.75 | 58.55 |
| ClickHouse Historical DW (497,919) | Q7: District-Level Temporal Aggregation | **MEASURED** | 497,919 | 69.50 | 73.99 | 37.27 | 87.05 | 85.50 |

## Part B — Real-Time Streaming Pipeline Performance (Separate Evaluation)

- **Kafka Status:** `ONLINE` | **Topic:** `chicago-crimes-stream`
- **Producer Replay:** `1,500` events at `166.84` events/sec (`HISTORICAL_REPLAY`)
- **Spark Structured Streaming:** `ACTIVE` (last micro-batch: `381.55 ms`, `207.05 eps`)
- **ClickHouse Stream Store:** `1,500` raw events | `21,483` 15-minute sliding-window rows
- **Streaming Query (Stream District Hourly Aggregation):** Mean `68.61 ms`, Median `52.71 ms`, P95 `151.37 ms`
- **Streaming Query (15-Min Sliding Window Query):** Mean `57.24 ms`, Median `57.55 ms`, P95 `60.53 ms`