# Chicago Crime Incident & Public Safety Analytics: Three Data Warehouse Architectures

This workspace contains the complete end-to-end project:
**"Chicago Crime Incident & Public Safety Analytics: Design and Implementation of Three Data Warehouse Architectures with OLAP, Dashboard Analytics and Predictive Data Mining"**

All project code, Docker stacks, SQL scripts, notebooks, benchmarks, and documentation live inside [`chicago-crime-dw/`](file:///d:/GitHub/EDA-Project/chicago-crime-dw).

Please refer to [`chicago-crime-dw/README.md`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/README.md) for complete setup, Docker deployment, benchmark execution, and live replay instructions.

### Key Deliverables:
- **12-Page Enterprise Streamlit Intelligence Platform:** [`chicago-crime-dw/dashboard/app.py`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/dashboard/app.py) (`.\.venv\Scripts\python.exe -m streamlit run chicago-crime-dw/dashboard/app.py`)
- **Architecture A — Batch DW (PostgreSQL 16):** [`chicago-crime-dw/docker-compose.yml`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/docker-compose.yml) & [`chicago-crime-dw/sql/`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/sql/)
- **Architecture B — Distributed DW (PostgreSQL + Citus):** [`chicago-crime-dw/distributed/docker-compose.citus.yml`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/distributed/docker-compose.citus.yml) & [`chicago-crime-dw/distributed/`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/distributed/)
- **Architecture C — Real-Time DW (Kafka + Spark + ClickHouse):** [`chicago-crime-dw/streaming/docker-compose.realtime.yml`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/streaming/docker-compose.realtime.yml) & [`chicago-crime-dw/streaming/`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/streaming/)
- **Comparative Benchmark Suite:** [`chicago-crime-dw/benchmarks/run_benchmarks.py`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/benchmarks/run_benchmarks.py)
- **Power BI Project (.pbip):** [`chicago-crime-dw/powerbi/ChicagoCrimeAnalytics.pbip`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/powerbi/ChicagoCrimeAnalytics.pbip)
- **Technical Guide PDF (18 Pages):** [`chicago-crime-dw/docs/Chicago_Crime_Project_Concepts_and_Technical_Guide.pdf`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/docs/Chicago_Crime_Project_Concepts_and_Technical_Guide.pdf)
- **Interactive Jupyter Notebooks:** [`chicago-crime-dw/notebooks/`](file:///d:/GitHub/EDA-Project/chicago-crime-dw/notebooks/)
