# Chicago Crime Incident & Public Safety Analytics: Three Data Warehouse Architectures

End-to-end data engineering, analytics, and predictive data mining platform implementing and benchmarking **three distinct Data Warehouse architectures** on **497,919** reported Chicago crime incidents (January 1, 2024 – December 31, 2025) from the City of Chicago Data Portal (`ijzp-q8t2`).

> **Project Scope:** *"Chicago Crime Incident & Public Safety Analytics: Design and Implementation of Three Data Warehouse Architectures with OLAP, Dashboard Analytics and Predictive Data Mining"*

All source code, Docker stacks, SQL scripts, ETL/ML pipelines, notebooks, benchmarks, Power BI project files, and documentation live inside [`chicago-crime-dw/`](chicago-crime-dw/). See [`chicago-crime-dw/README.md`](chicago-crime-dw/README.md) for the detailed ETL/OLAP step-by-step reproduction guide.

---

## Key Deliverables & Implemented Components

| Component | Description | Location |
| :--- | :--- | :--- |
| **Architecture A — Batch DW** | PostgreSQL 16 Alpine star/constellation schema (`dw.FactCrimeIncident`, `dw.FactAreaDailyPublicSafety`, conformed dimensions, `mart.PublicSafetyAnalyticsMart`) | [`chicago-crime-dw/docker-compose.yml`](chicago-crime-dw/docker-compose.yml), [`chicago-crime-dw/sql/`](chicago-crime-dw/sql/) |
| **Architecture B — Distributed DW** | Citus 12.1 + PostgreSQL cluster (1 coordinator + 2 workers) with reference dimensions & sharded fact tables | [`chicago-crime-dw/distributed/docker-compose.citus.yml`](chicago-crime-dw/distributed/docker-compose.citus.yml), [`chicago-crime-dw/distributed/`](chicago-crime-dw/distributed/) |
| **Architecture C — Real-Time DW** | Apache Kafka 3.7.0 + Apache Spark 3.5.1 Structured Streaming + ClickHouse 24.3 Alpine (live stream + historical bulk tables) | [`chicago-crime-dw/streaming/docker-compose.realtime.yml`](chicago-crime-dw/streaming/docker-compose.realtime.yml), [`chicago-crime-dw/streaming/`](chicago-crime-dw/streaming/) |
| **12-Page Streamlit Platform** | Interactive BI, OLAP Explorer, Architecture Lab, Live Operations, and Predictive Analytics web app | [`chicago-crime-dw/dashboard/app.py`](chicago-crime-dw/dashboard/app.py) |
| **Comparative Benchmark Suite** | Fair 497,919-row historical query/load benchmark (Q1–Q7 across all 3 engines) + streaming pipeline metrics | [`chicago-crime-dw/benchmarks/run_benchmarks.py`](chicago-crime-dw/benchmarks/run_benchmarks.py), [`chicago-crime-dw/benchmarks/BENCHMARK_REPORT.md`](chicago-crime-dw/benchmarks/BENCHMARK_REPORT.md) |
| **ETL, OLAP & ML Pipelines** | Socrata API extraction, curation, incremental loading, validation, index benchmarking, OLAP exports, and ML models | [`chicago-crime-dw/etl/`](chicago-crime-dw/etl/) |
| **Interactive Notebooks** | 6 Jupyter notebooks covering profiling, curation, EDA, regression, association mining, and decision tree classification | [`chicago-crime-dw/notebooks/`](chicago-crime-dw/notebooks/) |
| **Power BI Project (`.pbip`)** | Pre-built semantic model (`model.bim`), DAX measures, and report binding | [`chicago-crime-dw/powerbi/ChicagoCrimeAnalytics.pbip`](chicago-crime-dw/powerbi/ChicagoCrimeAnalytics.pbip) |
| **Platform Lifecycle Script** | PowerShell helper to start, load, benchmark, and tear down all three stacks and the dashboard | [`chicago-crime-dw/scripts/manage_platform.ps1`](chicago-crime-dw/scripts/manage_platform.ps1) |
| **Technical Docs & Guides** | Technical report (`.md`/`.docx`), PDF technical guides, ERD diagrams, architecture evaluation, and Viva Q&A | [`chicago-crime-dw/docs/`](chicago-crime-dw/docs/), [`VIVA_QNA.txt`](VIVA_QNA.txt) |

---

## 12-Page Enterprise Streamlit Dashboard

The Streamlit application ([`chicago-crime-dw/dashboard/app.py`](chicago-crime-dw/dashboard/app.py)) connects live to PostgreSQL (`mart.PublicSafetyAnalyticsMart`) with automatic fallback to `chicago-crime-dw/data/curated/crimes_curated.csv`, probes Citus/Kafka/Spark/ClickHouse health, and organizes 12 analytical pages into 5 groups:

1. **Overview:** `1. Executive Overview`
2. **Crime Analytics:** `2. Crime Patterns`, `3. Geographic Hotspots`, `4. Temporal Analysis`
3. **Data Engineering:** `5. Data Quality & ETL`, `6. Warehouse Design`, `7. OLAP Explorer`
4. **Architecture Lab:** `8. Architecture Comparison`, `9. Performance Benchmark`, `10. Live Operations`
5. **Data Mining:** `11. Predictive Analytics`, `12. Insights & Recommendations`

---

## Tech Stack & Dependencies

- **Languages & Runtime:** Python 3.10+, SQL, PowerShell
- **Data Warehouses & Streaming:** PostgreSQL 16 (`postgres:16-alpine`), Citus 12.1 (`citusdata/citus:12.1`), Apache Kafka 3.7.0 (`apache/kafka:3.7.0`), Apache Spark 3.5.1 (`apache/spark:3.5.1-python3`), ClickHouse 24.3 (`clickhouse/clickhouse-server:24.3-alpine`)
- **Python Libraries** ([`chicago-crime-dw/requirements.txt`](chicago-crime-dw/requirements.txt)): `pandas`, `numpy`, `scipy`, `scikit-learn`, `mlxtend`, `psycopg2-binary`, `SQLAlchemy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `requests`, `nbformat`, `jupyter`, `ipykernel`, `tqdm`, `python-dotenv`, `psutil`, `kafka-python-ng`, `clickhouse-connect`
- **BI & Documentation:** Microsoft Power BI Desktop (`.pbip`), Jupyter Notebooks

---

## Repository Structure

```text
EDA-Project/
├── README.md                                   # Project overview & quick-start guide
├── VIVA_QNA.txt                                # Comprehensive deliverables & viva Q&A manual
└── chicago-crime-dw/
    ├── .env.example                            # Environment variable template for all 3 stacks
    ├── docker-compose.yml                      # Architecture A: PostgreSQL 16 Batch DW
    ├── requirements.txt                        # Python dependencies
    ├── README.md                               # Detailed ETL/OLAP reproduction guide
    ├── config/                                 # Centralized settings & DB/ClickHouse clients
    │   ├── db.py
    │   └── settings.py
    ├── dashboard/                              # 12-page Streamlit intelligence platform
    │   ├── app.py
    │   ├── components/                         # Data loader, health probes, theme
    │   └── pages/                              # page_01_overview.py ... page_12_insights.py
    ├── data/
    │   ├── raw/crimes_2024_2025.csv            # Raw Socrata dataset (497,919 records)
    │   └── curated/crimes_curated.csv          # Curated dataset with derived features
    ├── distributed/                            # Architecture B: Citus Distributed DW
    │   ├── docker-compose.citus.yml
    │   ├── load_citus.py
    │   ├── verify_citus.py
    │   └── sql/                                # Citus init, distributed DDL & queries
    ├── streaming/                              # Architecture C: Kafka + Spark + ClickHouse
    │   ├── docker-compose.realtime.yml
    │   ├── kafka_producer.py                   # Historical event replay producer
    │   ├── replay_manager.py
    │   ├── spark_streaming_consumer.py         # Spark Structured Streaming job
    │   ├── load_clickhouse_historical.py       # 497,919-row ClickHouse bulk loader
    │   ├── clickhouse/init.sql
    │   └── state/                              # Producer & Spark runtime status JSONs
    ├── benchmarks/                             # Comparative benchmark suite & reports
    │   ├── run_benchmarks.py
    │   ├── BENCHMARK_REPORT.md
    │   └── results/
    ├── etl/                                    # Extraction, curation, loading, OLAP & ML scripts
    ├── sql/                                    # Batch DW schemas, dims, facts, indexes, OLAP, mart
    ├── notebooks/                              # 01_profiling.ipynb ... 06_decision_tree.ipynb
    ├── outputs/                                # Figures, summary tables, query timings, Power BI CSVs
    ├── powerbi/                                # ChicagoCrimeAnalytics.pbip & semantic model
    ├── scripts/
    │   └── manage_platform.ps1                 # PowerShell lifecycle & orchestration script
    └── docs/                                   # Technical reports, PDF guides, ERDs, findings
```

---

## Setup & Quick Start

### Prerequisites
- **Python 3.10+**
- **Docker & Docker Compose** (for PostgreSQL 16, Citus 12.1, Kafka, Spark, and ClickHouse)

### 1. Environment Setup
```powershell
python -m venv .venv --system-site-packages
.\.venv\Scripts\python.exe -m pip install -r chicago-crime-dw/requirements.txt
```
Optionally copy `chicago-crime-dw/.env.example` to `chicago-crime-dw/.env` to customize ports or credentials. Default ports:
- **Batch PostgreSQL 16:** `localhost:5432` (`chicago_crime_dw`)
- **Distributed Citus Coordinator:** `localhost:5433` (`chicago_crime_citus`)
- **Kafka Broker:** `localhost:9092` (topic `chicago-crimes-stream`)
- **ClickHouse:** HTTP `localhost:8123`, Native `localhost:9000` (`chicago_crime_rt`)

### 2. Deploy & Load the Three Warehouses

**Architecture A — Batch DW (PostgreSQL 16):**
```powershell
docker compose -f chicago-crime-dw/docker-compose.yml up -d
.\.venv\Scripts\python.exe chicago-crime-dw/etl/load_initial.py
.\.venv\Scripts\python.exe chicago-crime-dw/etl/load_incremental.py
.\.venv\Scripts\python.exe chicago-crime-dw/etl/validate.py
```

**Architecture B — Distributed DW (Citus Coordinator + 2 Workers):**
```powershell
docker compose -f chicago-crime-dw/distributed/docker-compose.citus.yml up -d
.\.venv\Scripts\python.exe chicago-crime-dw/distributed/load_citus.py
.\.venv\Scripts\python.exe chicago-crime-dw/distributed/verify_citus.py
```

**Architecture C — Real-Time DW (Kafka + Spark + ClickHouse):**
```powershell
docker compose -f chicago-crime-dw/streaming/docker-compose.realtime.yml up -d
# Load 497,919 historical rows into ClickHouse for fair analytical comparison
.\.venv\Scripts\python.exe chicago-crime-dw/streaming/load_clickhouse_historical.py
# Replay historical events through Kafka -> Spark Structured Streaming -> ClickHouse
.\.venv\Scripts\python.exe chicago-crime-dw/streaming/kafka_producer.py --speed 100 --limit 5000
```

### 3. Run Comparative Benchmarks
```powershell
.\.venv\Scripts\python.exe chicago-crime-dw/benchmarks/run_benchmarks.py --iterations 5
```

### 4. Launch the 12-Page Streamlit Dashboard
```powershell
.\.venv\Scripts\python.exe -m streamlit run chicago-crime-dw/dashboard/app.py
```
Opens at `http://localhost:8501`.

### 5. Lifecycle Helper (`manage_platform.ps1`)
You can also manage stacks, loading, benchmarks, and the dashboard from `chicago-crime-dw/`:
```powershell
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target batch -Action up
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target citus -Action up
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target realtime -Action up
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target benchmark
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target dashboard
.\chicago-crime-dw\scripts\manage_platform.ps1 -Target all-down
```

---

## Measured Benchmark Summary (497,919 Records)

From [`chicago-crime-dw/benchmarks/BENCHMARK_REPORT.md`](chicago-crime-dw/benchmarks/BENCHMARK_REPORT.md) (1 untimed warm-up + 5 timed iterations across identical curated records):

| Architecture | Verified Rows | Bulk Load Time | Storage Footprint |
| :--- | ---: | :--- | :--- |
| **Batch DW (PostgreSQL 16)** | 497,919 | 95.92 s (480k init) + 9.57 s (17.6k delta) | 283.29 MB |
| **Distributed DW (Citus 12.1)** | 497,919 | 37.44 s (13,299 rows/s) | 14.66 MB (coordinator) |
| **ClickHouse Historical DW** | 497,919 | 11.64 s (42,776.5 rows/s) | 9.2 MB (compressed) |

- **Predictive Data Mining (`etl/run_ml_models.py`):** Ridge Regression forecasting ($R^2 = 0.7826$, RMSE $= 3.425$), Apriori & FP-Growth association rule mining, and Class-Balanced Decision Tree arrest classification (ROC-AUC $= 0.7392$).
