# PMPML Smart Fleet Analytics — AWS Big Data Pipeline & 4-Layer Transit Decision Suite

[![Streamlit App](https://img.shields.io/badge/Streamlit_App-Live_Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://pmpml-smart-fleet-analytics.streamlit.app/)
[![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20S3%20%7C%20SQS%20%7C%20Lambda%20%7C%20Glue%20%7C%20Athena%20%7C%20RDS-FF9900?logo=amazonaws&logoColor=white)](#3-end-to-end-cloud-architecture--workflow)
[![Power BI](https://img.shields.io/badge/Power%20BI-4--Layer%20DirectQuery%20Suite-F2C811?logo=powerbi&logoColor=black)](#6-four-layer-power-bi-analytics-suite)
[![Domain](https://img.shields.io/badge/Domain-Smart%20Mobility%20%26%20Cloud%20BI-0D9488.svg)](#)

> **Live Interactive Dashboard:** [PMPML Smart Fleet Analytics (Streamlit Replica)](https://pmpml-smart-fleet-analytics.streamlit.app/)

An end-to-end **Cloud Big Data & Smart Transit Analytics** solution modeled on Pune's municipal bus network (**2,000 simulated buses**: `1,500` CNG + `500` Electric, plus `100` traffic-signal intersections). The pipeline ingests high-frequency GPS and sensor telemetry through **AWS (`EC2 → S3 → SQS → Lambda → Glue → Athena → RDS SQL Server`)**, enriches driving and geospatial proximity metrics via SQL window functions and Haversine math, and delivers a **4-layer Decision Suite** (Descriptive, Diagnostic, Predictive Rule-Based, and Prescriptive) in **Power BI DirectQuery** and an interactive in-memory **Streamlit** app.

| Project Snapshot | Details |
|---|---|
| **Business Domain** | Public Transit Operations, IoT Fleet Telemetry & Cloud Business Intelligence |
| **Simulated Scale** | `2,000` buses · `100` traffic signals · **`13,914,542` telemetry records** · **`42 GB` Parquet** |
| **Core Tools** | AWS (`EC2`, `S3`, `SQS`, `Lambda`, `Glue`, `Athena`, `RDS SQL Server`), Python (`boto3`, `pandas`, `pyodbc`, `streamlit`, `plotly`), Power BI & DAX |
| **Primary Deliverable** | Full AWS ETL & SQL pipeline, 4-page Power BI DirectQuery suite (`< 3s` query response), and a live in-memory Streamlit replica |
| **Key Operational Outcome** | Flagged **`47` high-risk buses** for immediate depot inspection, tracked **`145,389` hard-braking events**, and measured **`826 m`** average signal proximity |

> **Data Disclosure:** This project uses simulated telemetry for Pune's public bus network (CNG & EV). It does **not** connect to or redistribute live or proprietary PMPML operational data.

---

## 1. Business Context & Problem Statement

Large city bus fleets face costly operational blind spots when vehicle health sensors, GPS coordinates, and traffic-signal states sit in disconnected silos:
- **Reactive maintenance:** Breakdowns happen mid-route because vibration spikes, engine overheating (CNG), or low battery State of Charge (EV) are not flagged early.
- **Route & intersection congestion:** Transit managers lack a single view tying hard-braking events to specific routes and nearby traffic signals.
- **Mixed-fleet complexity:** CNG and electric buses require completely different health formulas and KPI monitoring.

This project solves all three challenges by unifying simulated bus and signal streams in a cloud data lake and turning raw pings into prioritized maintenance and dispatch actions.

---

## 2. What I Did, How I Did It & Business Impact

- **Architected and built the complete AWS cloud pipeline end-to-end:** Designed and implemented Python telemetry generators (`src/pmpml_generator.py`, `src/signal_telemetry_generator.py`), event-driven S3/SQS → Lambda → Glue ETL orchestration (`src/lambda_etl_coordinator.py`), Athena SQL enrichment, and batched `pyodbc` (`fast_executemany`, 5,000-row batches) loading into Amazon RDS SQL Server (`src/load_to_rds_flexible.py`).
- **Engineered SQL driving-event & geospatial enrichment in Amazon Athena:** Wrote `LAG()` window functions (`sql/02_enriched_analytics_ctas.sql`) to compute per-bus acceleration and detect **hard-braking events (`speed_delta < -5 km/h`)**, paired with a **±0.01° bounded Haversine geospatial join** (`distance_to_signal_km`) linking buses to nearby traffic signals.
- **Resolved three real cloud-engineering bottlenecks:** Migrated intermediate storage from CSV to **Parquet** (`42 GB` compressed) to eliminate EC2 memory pressure, fixed Athena GZIP export compatibility, and added targeted SQL Server indexes (`IX_enriched_bus_time`, `IX_enriched_route_fuel`) to bring Power BI DirectQuery response times **under 3 seconds**.
- **Designed a 4-Layer Power BI Decision Suite & live Streamlit replica:** Built 4 executive report pages (31 visuals total) covering Descriptive, Diagnostic, Predictive (rule-based), and Prescriptive actions—and built an in-memory **Streamlit replica** (`streamlit_app.py`) so stakeholders can test the exact Athena risk formulas and route filters in any browser without live AWS/RDS credentials.

---

## 3. End-to-End Cloud Architecture & Workflow

```mermaid
flowchart LR
    EC2["1. Amazon EC2<br/>Python IoT Simulators<br/>2,000 Buses + 100 Signals"] --> S3Raw["2. Amazon S3<br/>Raw JSON Data Lake"]
    S3Raw --> SQS["3. Amazon SQS<br/>Upload Events"]
    SQS --> Lambda["4. AWS Lambda<br/>ETL Coordinator"]
    Lambda --> Glue["5. AWS Glue<br/>Catalog & ETL"]
    Glue --> Athena["6. Amazon Athena<br/>SQL Enrichment<br/>LAG() + Haversine"]
    Athena --> S3Cur["7. Amazon S3<br/>Curated Parquet (42 GB)"]
    S3Cur --> Loader["8. Python Batch Loader<br/>pyodbc (5,000-row batches)"]
    Loader --> RDS["9. Amazon RDS<br/>SQL Server (Indexed)"]
    RDS --> PBI["10. Power BI DirectQuery<br/>4-Layer Decision Suite"]
```

1. **Telemetry Simulation (`EC2`):** Generates 3-second bus pings (`1,500` CNG + `500` EV across 5 routes) and 5-second signal phase updates (`100` intersections).
2. **Event-Driven Ingestion (`S3` + `SQS` + `Lambda` + `Glue`):** Lands raw JSON in S3, triggers Lambda via SQS, and catalogs schemas with AWS Glue.
3. **Analytical Enrichment (`Athena` SQL):** Calculates fuel-specific maintenance risk scores, `LAG()` hard-braking flags, and bounded Haversine distance to the nearest traffic signal, saving curated **Parquet** files back to S3.
4. **Serving & Indexing (`RDS SQL Server`):** Loads exported batches via `pyodbc` `fast_executemany` and indexes tables for sub-3-second DirectQuery response.
5. **Decision Delivery (`Power BI` + `Streamlit`):** Presents 4 analytical layers so depot managers move seamlessly from fleet overview to specific bus inspection orders.

---

## 4. Key Concepts Explained Simply

- **4-Layer Analytics (Descriptive → Diagnostic → Predictive → Prescriptive):** Moves management step by step from *what happened* (fleet KPIs), to *why it happened* (temperature/vibration root causes), to *which buses are at risk* (rule-based alerts), to *what to do next* (depot inspection dispatch).
- **Parquet Storage Format:** A compressed, column-oriented file format that cuts cloud storage size (`42 GB` for `13.9M` rows) and makes SQL analytics queries much faster than plain CSV.
- **SQL `LAG()` Window Function:** Looks at each bus's immediately previous speed reading so we can detect sudden deceleration (`> 5 km/h` drop) without complex self-joins.
- **Haversine Formula & `±0.01°` Bounding Box:** Calculates real-world distance on Earth's curved surface between a bus and nearby traffic signals, pre-filtered to a `±0.01°` box so the join runs fast at scale.
- **Power BI DirectQuery & Indexing:** Queries the SQL Server database live rather than importing everything into memory; adding composite indexes keeps dashboard load times under 3 seconds.
- **Rule-Based Risk Scoring:** Uses transparent operational thresholds (CNG vibration + engine temperature; EV battery SOC) to flag buses for inspection—distinct from a black-box ML model.

---

## 5. Verified Pipeline Snapshot & Engineering Outcomes

| Metric / Engineering Milestone | Verified Simulated Outcome |
|---|---|
| **Simulated Telemetry Processed** | **`13,914,542` records** across `2,000` buses (`5` routes: `R-10`, `R-12`, `R-20`, `R-42`, `R-100`) |
| **Curated Parquet Footprint** | **`42 GB`** compressed in Amazon S3 |
| **High-Risk Vehicles Flagged** | **`47` buses** prioritized for depot inspection |
| **Operational Snapshot KPIs** | **`30.00 km/h`** avg speed · **`145,389`** hard-braking events · **`826.00 m`** avg signal distance |
| **Query & Refresh Performance** | **`< 3 seconds`** DirectQuery response after RDS indexing (`3–5 min` semi-live batch cadence) |

Detailed table schemas, star-schema joins, and DAX measures are documented in [docs/data_schema_and_dax.md](docs/data_schema_and_dax.md).

---

## 6. Four-Layer Power BI Analytics Suite

| 1. Descriptive — Fleet Overview (14 Visuals) | 2. Diagnostic — Root-Cause Analysis (6 Visuals) |
|---|---|
| ![Descriptive Analytics — Fleet Overview](assets/01_descriptive_overview.png) | ![Diagnostic Analytics — Root-Cause Exploration](assets/02_diagnostic_root_cause.png) |
| *Tracks fleet KPIs, Pune GPS map, CNG/EV split, average risk by fuel type, and speed trends.* | *Correlates CNG engine temperature and vibration spikes with maintenance risk and route-level hard braking.* |

| 3. Predictive — Rule-Based Risk Alerts (7 Visuals) | 4. Prescriptive — Recommended Actions (4 Visuals) |
|---|---|
| ![Predictive Analytics — Risk Monitoring](assets/03_predictive_risk_alerts.png) | ![Prescriptive Analytics — Recommended Actions](assets/04_prescriptive_actions.png) |
| *High/Moderate/Low risk gauges, donut split, and route-level risk trend alerts.* | *Prioritized dispatch matrix (`Immediate Depot Inspection` vs. `Schedule Maintenance`) with signal proximity.* |

---

## 7. Repository Structure & Quick Start

```text
PMPML Smart Fleet Analytics/
├── assets/                                  # 4 Power BI dashboard screenshots
│   ├── 01_descriptive_overview.png
│   ├── 02_diagnostic_root_cause.png
│   ├── 03_predictive_risk_alerts.png
│   └── 04_prescriptive_actions.png
├── docs/
│   ├── data_schema_and_dax.md               # Star schema, data dictionary & DAX formulas
│   └── gemini_notebook_upload_pack.md
├── sql/
│   ├── 01_external_tables.sql               # Athena external tables over raw S3 JSON
│   ├── 02_enriched_analytics_ctas.sql       # Parquet CTAS with LAG() + Haversine + risk scores
│   ├── 03_unload_rds_export.sql             # Athena export stage for RDS loading
│   └── 04_rds_sqlserver_schema.sql          # SQL Server target schema & DirectQuery indexes
├── src/
│   ├── pmpml_generator.py                   # 2,000-bus telemetry simulator (S3 + SQS)
│   ├── signal_telemetry_generator.py        # 100-signal phase simulator (S3 + SQS)
│   ├── lambda_etl_coordinator.py            # SQS-triggered AWS Lambda Glue launcher
│   └── load_to_rds_flexible.py              # Batched pyodbc loader into RDS SQL Server
├── streamlit_app.py                         # Interactive in-memory 4-layer Streamlit replica
├── packages.txt                             # System dependencies for Streamlit Cloud
├── requirements.txt
├── .env.example                             # Placeholder-only AWS/RDS config template
├── .gitattributes
├── .gitignore
└── README.md
```

### Run the Interactive Streamlit Replica Locally (Zero AWS Setup Required)
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

### Run the Full AWS Pipeline (Requires Own AWS & RDS Environment)
1. Copy `.env.example` to `.env` and populate your own AWS bucket, region, and RDS credentials (never commit `.env` or `.pem` keys).
2. Run finite simulation tests with `MAX_BATCHES=3`: `python src/pmpml_generator.py` and `python src/signal_telemetry_generator.py`.
3. Execute `sql/01_external_tables.sql` → `02_enriched_analytics_ctas.sql` → `03_unload_rds_export.sql` in Athena, then `04_rds_sqlserver_schema.sql` in SQL Server, and run `python src/load_to_rds_flexible.py`.

---

## 8. Role Attribution, Limitations & Security

- **Role:** **Group Leader & Sole End-to-End Technical Implementer** (MBA Cloud & Big Data Analytics). Designed and built the AWS pipeline, Python telemetry simulators, Athena SQL enrichment, RDS schema/indexing, Power BI 4-layer suite, and Streamlit replica.
- **Limitations:** Uses simulated telemetry (not live PMPML systems) and transparent rule-based risk heuristics (not a trained ML failure model). Future production upgrades include AWS IoT Core, Kinesis Firehose, Amazon SageMaker predictive maintenance, and SNS/Slack alerts.
- **Security:** All credentials, `.env` files, `.pem` keys, and AWS account identifiers are excluded via `.gitignore`.
