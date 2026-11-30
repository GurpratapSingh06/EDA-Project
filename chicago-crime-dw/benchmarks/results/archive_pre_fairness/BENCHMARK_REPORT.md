# Comparative Warehouse Performance Benchmark Report

- **Generated (UTC):** 2026-11-30T20:29:03Z
- **Host OS:** Windows-11-10.0.26200-SP0
- **Hardware:** 12 Logical CPUs | 7.68 GB RAM (0.64 GB available)
- **Iterations per Query:** 5

## 1. Architecture Connectivity & Dataset Status

- **Batch DW (PostgreSQL 16):** `ONLINE` (497,919 rows, 283.29 MB)
- **Distributed DW (Citus + PostgreSQL):** `ONLINE` (2 active workers, 497,919 rows)
- **Real-Time DW (ClickHouse):** `ONLINE` (1,500 events)

## 2. Live Comparative Query Latency Results

| Architecture | Query | Status | Mean (ms) | Median (ms) | P95 (ms) | Rows |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| Batch DW (PostgreSQL 16) | Q1: Total Incidents by Year & Month | **MEASURED** | 133.35 | 59.81 | 358.32 | 24 |
| Batch DW (PostgreSQL 16) | Q2: Crime Counts by District | **MEASURED** | 82.06 | 72.83 | 113.13 | 24 |
| Batch DW (PostgreSQL 16) | Q3: Crime Category Distribution | **MEASURED** | 74.22 | 73.29 | 86.87 | 5 |
| Batch DW (PostgreSQL 16) | Q4: Arrest Rates by Crime Type | **MEASURED** | 72.57 | 70.26 | 87.21 | 31 |
| Batch DW (PostgreSQL 16) | Q5: Community Area Daily Aggregation | **MEASURED** | 33.93 | 9.19 | 108.84 | 20 |
| Batch DW (PostgreSQL 16) | Q6: Hourly Crime Distribution | **MEASURED** | 63.02 | 63.45 | 68.05 | 24 |
| Batch DW (PostgreSQL 16) | Q7: District-Level Temporal Aggregation | **MEASURED** | 101.26 | 93.70 | 121.92 | 192 |
| Distributed DW (Citus + PostgreSQL) | Q1: Total Incidents by Year & Month | **MEASURED** | 71.35 | 40.42 | 176.92 | 24 |
| Distributed DW (Citus + PostgreSQL) | Q2: Crime Counts by District | **MEASURED** | 222.83 | 201.68 | 316.15 | 24 |
| Distributed DW (Citus + PostgreSQL) | Q3: Crime Category Distribution | **MEASURED** | 72.58 | 69.47 | 80.34 | 5 |
| Distributed DW (Citus + PostgreSQL) | Q4: Arrest Rates by Crime Type | **MEASURED** | 86.03 | 84.93 | 94.44 | 31 |
| Distributed DW (Citus + PostgreSQL) | Q5: Community Area Daily Aggregation | **MEASURED** | 12.46 | 6.53 | 31.77 | 20 |
| Distributed DW (Citus + PostgreSQL) | Q6: Hourly Crime Distribution | **MEASURED** | 73.63 | 72.65 | 78.77 | 24 |
| Distributed DW (Citus + PostgreSQL) | Q7: District-Level Temporal Aggregation | **MEASURED** | 205.84 | 190.66 | 249.59 | 192 |
| Real-Time DW (ClickHouse) | Q1: Total Incidents by Year & Month | **MEASURED** | 112.85 | 110.61 | 229.46 | 24 |
| Real-Time DW (ClickHouse) | Q2: Crime Counts by District | **MEASURED** | 52.97 | 51.93 | 57.01 | 22 |
| Real-Time DW (ClickHouse) | Q3: Crime Category Distribution | **MEASURED** | 52.26 | 53.81 | 79.38 | 5 |
| Real-Time DW (ClickHouse) | Q4: Arrest Rates by Crime Type | **MEASURED** | 54.48 | 52.65 | 59.75 | 18 |
| Real-Time DW (ClickHouse) | Q5: Community Area Daily Aggregation | **MEASURED** | 58.64 | 65.52 | 82.66 | 20 |
| Real-Time DW (ClickHouse) | Q6: Hourly Crime Distribution | **MEASURED** | 52.17 | 52.00 | 57.58 | 24 |
| Real-Time DW (ClickHouse) | Q7: District-Level Temporal Aggregation | **MEASURED** | 55.96 | 56.24 | 59.57 | 165 |

## 3. Verified Prior Batch DW Baseline (`outputs/results/query_timings.csv`)

| Query | Name | Pre-Index (ms) | Post-Index (ms) |
| :--- | :--- | ---: | ---: |
| Q1 | District Incident and Arrest Rollup | 274.77 | 289.49 |
| Q2 | Crime Category and TimeBand Multi-Dimensional Dice | 249.83 | 255.95 |
| Q3 | Monthly Temporal Trend and Domestic Violence Slice | 245.3 | 253.56 |
| Q4 | High-Crime Community Area Violent Crime Drill-Down | 289.05 | 248.24 |
| Q5 | Hour of Day by Day of Week Activity Grid (Pivot) | 284.1 | 281.76 |