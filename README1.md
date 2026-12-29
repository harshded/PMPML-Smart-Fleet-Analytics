# PMPML Smart Fleet Analytics — End-to-End AWS Big Data & Power BI Pipeline

> **Role & Project Context:** Academic Cloud & Big Data Analytics Project (MBA Business Analytics, Semester III — officially Group 8). **Group Leader & Sole End-to-End Technical Implementation** across AWS cloud architecture, Python telemetry simulation & ETL, Athena SQL enrichment, RDS SQL Server modeling, and the 4-layer Power BI dashboard.  
> **Data Notice:** Telemetry data is **simulated** for Pune's public bus network (CNG & EV fleet) to model realistic big-data ingestion, enrichment, and BI workflows. It is not live or proprietary PMPML operational data.

---

## Overview

A cloud-based Smart Fleet Analytics architecture designed around the **5Vs of Big Data** (Volume, Velocity, Variety, Veracity, Value) to turn high-frequency IoT bus and traffic-signal telemetry into a **4-layer Power BI decision suite**: Descriptive, Diagnostic, Predictive, and Prescriptive analytics.

**Core Stack:** Python (`boto3`, `pandas`, `pyodbc`) · Amazon EC2 · S3 · SQS · AWS Lambda · AWS Glue & Crawler · Amazon Athena (SQL, `LAG()`, Haversine) · Amazon RDS (SQL Server) · AWS IAM · Power BI DirectQuery

---

## Business Problem

Large municipal transit fleets (modeled on PMPML's 2,000+ buses across Pune and Pimpri-Chinchwad) face operational blind spots when telemetry and maintenance logs stay fragmented:
- Reactive rather than proactive maintenance scheduling, causing avoidable vehicle downtime.
- Limited real-time visibility into route-level congestion, hard braking, and signal proximity.
- Uneven utilization and health monitoring across mixed **CNG** and **Electric (EV)** bus sub-fleets.

---

## System Architecture

```mermaid
flowchart LR
    EC2["Amazon EC2<br/>(Python IoT Simulators:<br/>2,000 Buses + 100 Signals)"] --> S3Raw["Amazon S3<br/>(Raw JSON Data Lake)"]
    S3Raw --> SQS["Amazon SQS<br/>(Upload Events)"]
    SQS --> Lambda["AWS Lambda<br/>(ETL Coordinator)"]
    Lambda --> Glue["AWS Glue & Crawler<br/>(Schema & ETL Job)"]
    Glue --> Athena["Amazon Athena<br/>(SQL Enrichment:<br/>LAG + Haversine)"]
    Athena --> S3Cur["Amazon S3<br/>(Parquet Enriched Layer)"]
    S3Cur --> Loader["Python Batch Loader<br/>(pyodbc fast_executemany)"]
    Loader --> RDS["Amazon RDS<br/>(SQL Server)"]
    RDS --> PBI["Power BI DirectQuery<br/>(4-Layer Analytics Suite)"]
```

---

## Scope & Data Summary

| Parameter | Verified Specification (Simulated) |
|---|---|
| Fleet Simulated | **2,000 buses** (1,500 CNG + 500 Electric) across 5 routes (`R-10`, `R-12`, `R-20`, `R-42`, `R-100`) |
| Signal Grid Simulated | **100 traffic signal intersections** (`SIGNAL-001`–`SIGNAL-100`) within Pune GPS bounds |
| Ingestion Frequency | Every **3 seconds** (buses) and **5 seconds** (signals) |
| Total Records Processed | **13,914,542** simulated telemetry records |
| Storage Footprint | **42 GB** compressed Parquet in Amazon S3 |
| Serving Latency | **< 3 seconds** DirectQuery dashboard response (after RDS indexing) |

Full column-level schema and Power BI visual map: [docs/data_schema_and_dax.md](docs/data_schema_and_dax.md).

---

## Methodology & Repository Structure

```text
01-pmpml-smart-fleet-analytics/
├── assets/
│   ├── 01_descriptive_overview.png     # Page 1: Fleet Overview & Route Map
│   ├── 02_diagnostic_root_cause.png    # Page 2: Temp/Vibration & Hard Braking
│   ├── 03_predictive_risk_alerts.png   # Page 3: Risk Gauges & Route Trend
│   └── 04_prescriptive_actions.png     # Page 4: Signal Proximity & Action Matrix
├── src/
│   ├── pmpml_generator.py              # 2,000-bus CNG/EV telemetry simulator -> S3 + SQS
│   ├── signal_telemetry_generator.py   # 100-signal phase state simulator -> S3 + SQS
│   ├── lambda_etl_coordinator.py       # SQS-triggered Lambda launching AWS Glue ETL
│   └── load_to_rds_flexible.py         # Streaming gzip CSV -> RDS SQL Server (5,000-row batches)
├── sql/
│   ├── 01_external_tables.sql          # Athena external JSON table DDL
│   ├── 02_enriched_analytics_ctas.sql  # Parquet CTAS: LAG() acceleration, risk score, Haversine join
│   ├── 03_unload_rds_export.sql        # Athena UNLOAD staging export for RDS
│   └── 04_rds_sqlserver_schema.sql     # SQL Server target table DDL + DirectQuery indexes
├── docs/
│   ├── data_schema_and_dax.md          # Data dictionary, star schema & 4-page PBIX map
│   └── gemini_notebook_upload_pack.md  # Grounded interview/verification upload pack
├── .env.example                        # Environment variable template (no secrets)
├── .gitignore                          # Excludes *.pem, *.env, *.pbix, raw data dumps
└── requirements.txt
```

### Key Analytical SQL Highlights (`sql/02_enriched_analytics_ctas.sql`)
- **Fuel-specific maintenance risk score:** Weights vibration and engine temperature for CNG buses, and battery State-of-Charge degradation for EV buses.
- **Window-function driver kinematics:** Uses `LAG(b.speed_kmh, 1) OVER (PARTITION BY b.bus_vin ORDER BY b.timestamp)` to derive `acceleration_rate` and flag `hard_braking_flag` events.
- **Geospatial Haversine proximity join:** Computes great-circle `distance_to_signal_km` between buses and nearby traffic signals bounded within a `±0.01°` lat/lon window to limit join blow-up.

---

## Verified Results & Power BI 4-Layer Dashboard

The Power BI report (`PMPML_Smart_Fleet_Analytics.pbix`, exported as `.pbit` template + PNGs for GitHub) organizes insights into four progressive analytics layers:

1. **Descriptive Analytics (14 visuals):** Operational KPI cards (`Total Buses`, `Average Speed (Km/h)`, `Average Engine Temperature`, `Avg Battery SOC(%)`, `Fleet Health Status`), Pune City route map, fuel distribution donut, risk by fuel column chart, and speed trend line.  
   ![Descriptive Analytics](assets/01_descriptive_overview.png)
2. **Diagnostic Analytics (6 visuals):** Root-cause scatter plots (Engine Temperature vs. Risk, Vibration vs. Risk) and Hard Braking Events by Route.  
   ![Diagnostic Analytics](assets/02_diagnostic_root_cause.png)
3. **Predictive Analytics (7 visuals):** 3 risk-tier gauges (`High`, `Moderate`, `Low Risk Buses`), risk split donut, and average risk trend by route over time.  
   ![Predictive Analytics](assets/03_predictive_risk_alerts.png)
4. **Prescriptive Analytics (4 visuals):** Recommendation Matrix featuring `_Key_Measures.Prescribed Action`, signal proximity (`Average Distance to Signal (m)`), and hard-braking counts by VIN/route/phase.  
   ![Prescriptive Analytics](assets/04_prescriptive_actions.png)

### Documented Engineering Outcomes (Simulated Environment)
- Processed **13,914,542** simulated records across **2,000** vehicles into **42 GB** of Parquet storage.
- Captured dashboard snapshot KPIs (simulated fleet): **30.00 km/h** average speed, **145,389** hard-braking events, and **826.00 m** average distance to the nearest signal.
- Shifted intermediate storage from CSV to Parquet after hitting EC2 memory pressure; resolved Athena GZIP-export incompatibility and Power BI DirectQuery join latency via SQL Server indexing (`IX_enriched_bus_time`, `IX_enriched_route_fuel`).
- Flagged **47** simulated high-risk vehicles (high vibration + elevated engine temperature) for prioritized maintenance inspection in the scenario analysis.

---

## Quickstart & Configuration

1. Copy `.env.example` to `.env` and populate your own AWS bucket, region, and RDS credentials (**never commit `.env` or `.pem` keys**).
2. Install dependencies: `pip install -r requirements.txt`
3. Run a finite simulation test batch: set `MAX_BATCHES=3` in `.env`, then run `python src/pmpml_generator.py` and `python src/signal_telemetry_generator.py`.
4. Deploy `src/lambda_etl_coordinator.py` behind an SQS trigger pointing to your Glue job.
5. Execute SQL scripts in order: `01_external_tables.sql` → `02_enriched_analytics_ctas.sql` → `03_unload_rds_export.sql` (Athena) and `04_rds_sqlserver_schema.sql` (SQL Server).
6. Run `python src/load_to_rds_flexible.py` to stream S3 exports into RDS, then point your Power BI `.pbit` template to the database.

---

## Limitations, Role & Future Scope

- **Simulation vs. Production:** Telemetry is generated synthetically with rule-based maintenance risk scores rather than real sensor feeds or trained ML failure models.
- **Refresh Cadence:** Power BI DirectQuery operates on a semi-live cadence (~3–5 minutes) aligned to batch ingestion.
- **Planned Production Upgrades:** Replace EC2 simulators with **AWS IoT Core + Kinesis Data Firehose**, train predictive maintenance models in **Amazon SageMaker**, add **SNS/Slack** alerting, and govern access via **AWS Lake Formation**.
- **Academic Attribution:** Completed for *Cloud and Big Data Analytics (MBA Business Analytics, Semester III)*. Officially a Group 8 academic project; **Harshad Malgonde** served as **Group Leader** and executed the end-to-end technical implementation (architecture, Python scripts, Athena SQL, RDS loader, Power BI dashboard, and report).
