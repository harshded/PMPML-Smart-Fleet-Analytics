# PMPML Smart Fleet Analytics
### End-to-End AWS Big Data Pipeline, Athena SQL Enrichment & 4-Layer Power BI Decision Suite

> **Academic project:** Cloud and Big Data Analytics — MBA Business Analytics, Semester III  
> **Team:** Group 8 · **Role:** Group Leader and sole end-to-end technical implementer  
> **Implementation scope:** AWS architecture, Python telemetry simulation and ETL, Athena SQL enrichment, Amazon RDS SQL Server modelling, and the four-layer Power BI dashboard.  
>
> **Data disclosure:** This project uses simulated telemetry for Pune's public bus network, covering CNG and electric buses. It does **not** use live or proprietary PMPML operational data.

---

## Executive Impact & Contribution Highlights

- **Architected** an end-to-end 4-layer AWS cloud telemetry pipeline (`EC2 → S3 → SQS → Lambda → Glue → Athena → RDS SQL Server`) simulating live Pune public-transit GPS & traffic-signal streams to eliminate blind spots in route-delay monitoring.
- **Engineered** an Athena SQL Haversine geospatial join (`distance_to_signal_km`) and DDL schema to pinpoint bus-to-signal congestion bottlenecks across major urban corridors.
- **Delivered** a 4-page Power BI executive dashboard and an interactive in-memory **Streamlit replica** (`streamlit_app.py`) enabling recruiters and transit planners to inspect fleet KPIs, depot utilization, and congestion heatmaps without live RDS credentials.

---

## Interactive Demo (Streamlit Community Cloud)


 [![Streamlit App](https://img.shields.io/badge/Streamlit_App-Live_Dashboard_-FF4B4B?logo=streamlit&logoColor=white)](https://pmpml-smart-fleet-analytics.streamlit.app/)

- **Live Demo (Streamlit Community Cloud):** [`https://pmpml-smart-fleet-analytics.streamlit.app/`](https://pmpml-smart-fleet-analytics.streamlit.app/)





### Why a Streamlit Replica?
Power BI **Publish-to-Web is disabled** on the institutional student tenant, and the live **Amazon RDS SQL Server / Amazon Athena** backend is kept offline for cost control and credential security. To provide an interactive browser experience without exposing infrastructure secrets, `streamlit_app.py` replicates the **4-Layer Power BI Decision Suite** (Descriptive, Diagnostic, Predictive Rule-Based, and Prescriptive) entirely **in memory**—implementing the same Pune telemetry generator logic (`src/pmpml_generator.py`, `src/signal_telemetry_generator.py`) and Athena SQL transformations (`sql/02_enriched_analytics_ctas.sql`: fuel-specific risk scoring, `LAG()` hard-braking detection, and Haversine `±0.01°` signal proximity).


---
## Project at a Glance

PMPML Smart Fleet Analytics is an end-to-end cloud analytics solution designed to demonstrate how high-frequency fleet and traffic-signal telemetry can be ingested, enriched, stored, and transformed into operational insights.

The architecture applies the **5Vs of Big Data — Volume, Velocity, Variety, Veracity, and Value** — and delivers a four-layer Power BI decision suite:

1. **Descriptive:** What is happening across the simulated fleet?
2. **Diagnostic:** What operational conditions may be associated with elevated risk?
3. **Predictive:** Which vehicles are flagged as higher risk by the rule-based scoring logic?
4. **Prescriptive:** What actions are recommended by the analytical rules?

The project models a municipal transit environment based on a fleet of more than 2,000 buses operating across Pune and Pimpri-Chinchwad.

### Technology Stack

| Layer | Technologies |
|---|---|
| Telemetry simulation | Python, `boto3`, `pandas` |
| Compute and ingestion | Amazon EC2, Amazon S3, Amazon SQS |
| Event-driven orchestration | AWS Lambda |
| Cataloguing and ETL | AWS Glue, AWS Glue Crawler |
| Query and enrichment | Amazon Athena, SQL, window functions, Haversine distance |
| Serving database | Amazon RDS for SQL Server, `pyodbc` |
| Business intelligence | Power BI, DAX, DirectQuery |
| Development and configuration | Python, SQL, environment-variable configuration |

---

## Business Problem

Large municipal transit fleets can face operational blind spots when vehicle telemetry, maintenance indicators, and traffic context are stored in disconnected systems.

This project models three operational challenges:

- **Reactive maintenance:** Limited ability to identify vehicles that may require inspection before a potential issue becomes more serious.
- **Limited route visibility:** Difficulty examining route-level congestion indicators, hard-braking events, and proximity to traffic signals in a consolidated view.
- **Mixed-fleet monitoring:** Different monitoring considerations for CNG and electric vehicles, including engine temperature and vibration for CNG buses and battery State of Charge (SOC) for EVs.

The solution brings simulated telemetry into a cloud-based data pipeline and makes the enriched information available for interactive analysis.

---

## End-to-End Architecture

```mermaid
flowchart LR
    EC2["Amazon EC2<br/>Python IoT Simulators<br/>2,000 Buses + 100 Signals"]
    S3Raw["Amazon S3<br/>Raw JSON Data Lake"]
    SQS["Amazon SQS<br/>Upload Events"]
    Lambda["AWS Lambda<br/>ETL Coordinator"]
    Glue["AWS Glue & Crawler<br/>Schema Discovery and ETL"]
    Athena["Amazon Athena<br/>SQL Enrichment<br/>LAG + Haversine"]
    S3Cur["Amazon S3<br/>Enriched Parquet Layer"]
    Loader["Python Batch Loader<br/>pyodbc fast_executemany"]
    RDS["Amazon RDS<br/>SQL Server"]
    PBI["Power BI DirectQuery<br/>Four-Layer Analytics Suite"]

    EC2 --> S3Raw
    S3Raw --> SQS
    SQS --> Lambda
    Lambda --> Glue
    Glue --> Athena
    Athena --> S3Cur
    S3Cur --> Loader
    Loader --> RDS
    RDS --> PBI
```

### Pipeline Stages

1. **Generate telemetry:** Python simulators create bus and traffic-signal telemetry.
2. **Land raw data:** JSON telemetry is written to Amazon S3.
3. **Trigger processing:** Amazon SQS events invoke AWS Lambda orchestration.
4. **Discover and transform:** AWS Glue and its crawler support schema discovery and ETL processing.
5. **Enrich in Athena:** SQL applies window functions, risk-scoring logic, and geospatial proximity calculations.
6. **Store curated data:** Enriched output is written in Parquet format to Amazon S3.
7. **Load the serving database:** A Python batch loader transfers the exported data into Amazon RDS for SQL Server.
8. **Explore in Power BI:** Power BI DirectQuery connects to the serving database for the four-layer dashboard.

---

## Scope & Simulated Data Summary

| Parameter | Project specification |
|---|---:|
| Simulated fleet | **2,000 buses** |
| CNG buses | **1,500** |
| Electric buses | **500** |
| Simulated routes | **5** — `R-10`, `R-12`, `R-20`, `R-42`, `R-100` |
| Traffic-signal intersections | **100** — `SIGNAL-001` to `SIGNAL-100` |
| Bus telemetry frequency | Every **3 seconds** |
| Signal telemetry frequency | Every **5 seconds** |
| Simulated telemetry records processed | **13,914,542** |
| Compressed Parquet storage footprint | **42 GB** |
| Dashboard response snapshot | **Under 3 seconds** after RDS indexing |

The bus and signal locations are simulated within Pune GPS bounds. These figures describe the project's simulated processing environment, not actual PMPML fleet operations.

For the column-level schema, data dictionary, star-schema details, and Power BI visual mapping, see [`docs/data_schema_and_dax.md`](docs/data_schema_and_dax.md).

---

## Repository Structure

```text
.
├── assets/
│   ├── 01_descriptive_overview.png
│   ├── 02_diagnostic_root_cause.png
│   ├── 03_predictive_risk_alerts.png
│   └── 04_prescriptive_actions.png
├── src/
│   ├── pmpml_generator.py
│   ├── signal_telemetry_generator.py
│   ├── lambda_etl_coordinator.py
│   └── load_to_rds_flexible.py
├── sql/
│   ├── 01_external_tables.sql
│   ├── 02_enriched_analytics_ctas.sql
│   ├── 03_unload_rds_export.sql
│   └── 04_rds_sqlserver_schema.sql
├── docs/
│   ├── data_schema_and_dax.md
│   └── gemini_notebook_upload_pack.md
├── .env.example
├── .gitignore
├── packages.txt
├── requirements.txt
├── streamlit_app.py
└── README.md
```

### Main Components

| File | Purpose |
|---|---|
| `streamlit_app.py` | Interactive Streamlit 4-layer analytics replica operating on in-memory simulated Pune bus/signal telemetry. |
| `packages.txt` | System package manifest (`unixodbc-dev`) for clean `pyodbc` builds on Streamlit Community Cloud. |
| `src/pmpml_generator.py` | Simulates telemetry for 2,000 CNG and EV buses and publishes data to S3 and SQS. |
| `src/signal_telemetry_generator.py` | Simulates the phase state of 100 traffic signals and publishes data to S3 and SQS. |
| `src/lambda_etl_coordinator.py` | Uses SQS-triggered AWS Lambda orchestration to launch the AWS Glue ETL job. |
| `src/load_to_rds_flexible.py` | Loads exported data into RDS SQL Server using `pyodbc` and batched inserts. |
| `sql/01_external_tables.sql` | Defines Athena external tables over raw JSON data. |
| `sql/02_enriched_analytics_ctas.sql` | Creates the enriched Parquet analytics layer. |
| `sql/03_unload_rds_export.sql` | Exports staged data from Athena for loading into RDS. |
| `sql/04_rds_sqlserver_schema.sql` | Defines the SQL Server target schema and DirectQuery indexes. |
| `docs/data_schema_and_dax.md` | Documents the data schema, star schema, DAX, and dashboard page/visual mapping. |
| `docs/gemini_notebook_upload_pack.md` | Provides a grounded project context and verification pack. |

---

## SQL & Data Engineering Highlights

The Athena enrichment layer combines fleet telemetry, operational rules, and traffic-signal context.

### 1. Fuel-Specific Maintenance Risk Score

The risk-scoring logic reflects the different monitoring considerations for each vehicle type:

- **CNG buses:** Uses vibration and engine-temperature indicators.
- **Electric buses:** Uses battery State-of-Charge degradation indicators.

These are rule-based analytical scores. The project does not claim to have trained a machine-learning failure-prediction model.

### 2. Window Functions for Driving Events

The enrichment query uses `LAG()` to compare a bus's current speed with its previous recorded speed, partitioned by vehicle and ordered by timestamp.

```sql
LAG(b.speed_kmh, 1)
OVER (
    PARTITION BY b.bus_vin
    ORDER BY b.timestamp
)
```

The resulting change in speed is used to derive `acceleration_rate` and identify `hard_braking_flag` events.

### 3. Geospatial Signal-Proximity Analysis

The pipeline uses the **Haversine formula** to calculate great-circle distance between bus coordinates and nearby traffic-signal coordinates.

A bounded latitude/longitude window of **±0.01°** is used to limit the number of candidate matches before the distance calculation.

The enriched output includes `distance_to_signal_km`, allowing the dashboard to examine vehicle proximity to signal intersections.

### 4. Curated Storage and Database Loading

- Enriched analytics are stored in Parquet format in Amazon S3.
- A Python batch loader transfers exported data into RDS SQL Server.
- The loader uses `pyodbc` with `fast_executemany` and **5,000-row batches**.
- SQL Server indexes support the Power BI DirectQuery workload.

---

## Power BI — Four-Layer Analytics Suite

The Power BI report, `PMPML_Smart_Fleet_Analytics.pbix`, is organized into four analytical layers. The repository includes PNG screenshots for the GitHub project presentation and a `.pbit` template export for report reuse.

### 1. Descriptive Analytics — Fleet Overview




![Descriptive Analytics — Fleet Overview](assets/01_descriptive_overview.png)



**14 visuals**, including:

- Fleet KPI cards: Total Buses, Average Speed (km/h), Average Engine Temperature, Average Battery SOC (%), and Fleet Health Status.
- Pune route map.
- Fuel-type distribution.
- Average risk by fuel type.
- Speed trend.
- Route and fuel slicers.

### 2. Diagnostic Analytics — Root-Cause Exploration



![Diagnostic Analytics — Root-Cause Exploration](assets/02_diagnostic_root_cause.png)


**6 visuals**, including:

- Engine temperature versus risk scatter plot.
- Vibration versus risk scatter plot.
- Hard-braking events by route.

### 3. Predictive Analytics — Risk Monitoring



![Predictive Analytics — Risk Monitoring](assets/03_predictive_risk_alerts.png)


**7 visuals**, including:

- High-, moderate-, and low-risk vehicle gauges.
- Risk distribution donut chart.
- Average risk trend by route over time.

The risk indicators represent the project's rule-based scoring approach and should not be interpreted as output from a trained predictive maintenance model.

### 4. Prescriptive Analytics — Recommended Actions



![Prescriptive Analytics — Recommended Actions](assets/04_prescriptive_actions.png)



**4 visuals**, including:

- Recommendation Matrix featuring `_Key_Measures.Prescribed Action`.
- Average distance to signal.
- Hard-braking counts by VIN, route, and signal phase.
- Supporting operational KPIs.

---



### Run Locally

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

---

## Results & Engineering Outcomes

### Simulated Processing Results

- Processed **13,914,542 simulated telemetry records** across **2,000 vehicles**.
- Stored **42 GB of compressed Parquet data** in Amazon S3.
- Flagged **47 simulated high-risk vehicles** for prioritized maintenance inspection within the scenario analysis.
- Dashboard snapshot KPIs included:
  - **30.00 km/h** average fleet speed.
  - **145,389** hard-braking events.
  - **826.00 m** average distance to the nearest signal.

### Engineering Challenges Addressed

| Challenge | Response documented in the project |
|---|---|
| EC2 memory pressure during intermediate processing | Shifted intermediate storage from CSV to Parquet. |
| Athena GZIP-export incompatibility | Adjusted the export and data-transfer workflow. |
| Power BI DirectQuery join latency | Added SQL Server indexes: `IX_enriched_bus_time` and `IX_enriched_route_fuel`. |

The project documents a dashboard response snapshot of **under 3 seconds after RDS indexing**. The broader Power BI refresh cadence is semi-live, approximately **3–5 minutes**, aligned with batch ingestion. These figures describe different aspects of the workflow: query response and data refresh cadence.

---

## Setup & Quickstart

This repository contains the project code, SQL, documentation, and dashboard screenshots. Running the complete pipeline requires separately configured AWS resources and database infrastructure.

### Prerequisites

- Python environment compatible with the dependencies in `requirements.txt`.
- AWS account and permissions for the services used by the project.
- Configured S3 bucket, SQS queue, Lambda function, Glue job/catalog, and Athena database.
- Amazon RDS for SQL Server instance and appropriate database permissions.
- Power BI Desktop for connecting the report template to the serving database.

### 1. Configure Environment Variables

Copy the example configuration:

```bash
cp .env.example .env
```

On Windows Command Prompt:

```bat
copy .env.example .env
```

Populate the values for your own AWS bucket, AWS region, and RDS connection. Keep real credentials and private keys out of source control.

**Never commit `.env`, `.pem`, private keys, passwords, access tokens, or production connection strings.**

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run a Finite Simulation Test

Set `MAX_BATCHES=3` in `.env`, then run the bus and signal simulators:

```bash
python src/pmpml_generator.py
python src/signal_telemetry_generator.py
```

### 4. Configure Event-Driven ETL

Deploy `src/lambda_etl_coordinator.py` and configure the SQS trigger to invoke the Lambda function, with the function configured to launch the intended AWS Glue job.

### 5. Execute SQL Scripts

Run the Athena scripts in sequence:

```text
01_external_tables.sql
02_enriched_analytics_ctas.sql
03_unload_rds_export.sql
```

Run `04_rds_sqlserver_schema.sql` against the SQL Server database to create the target schema and indexes.

### 6. Load the Enriched Data into RDS

```bash
python src/load_to_rds_flexible.py
```

### 7. Connect Power BI

Open the Power BI `.pbit` template and configure its data-source connection to the RDS SQL Server database.

> **Configuration note:** AWS resources, IAM permissions, database credentials, bucket names, and connection details must be supplied for the environment where the project is run. Do not use credentials from another person's deployment.

---

## Limitations & Future Scope

### Current Project Limitations

- **Simulated rather than live telemetry:** Bus and signal data are synthetically generated; the project does not connect to PMPML's live operational systems.
- **Rule-based risk scoring:** Maintenance risk scores are based on defined rules and indicators, not a trained machine-learning model using verified failure labels.
- **Batch-aligned refresh:** Power BI DirectQuery operates with a semi-live refresh cadence of approximately 3–5 minutes, aligned with batch ingestion.
- **Academic prototype:** The architecture demonstrates an end-to-end analytics workflow; it is not represented as a production deployment for PMPML.

### Planned Production Upgrades

The project identifies the following potential extensions:

- Replace EC2-based telemetry simulators with **AWS IoT Core** and **Kinesis Data Firehose**.
- Train predictive-maintenance models using **Amazon SageMaker**.
- Add event and risk notifications through **Amazon SNS / Slack**.
- Strengthen data governance and access controls through **AWS Lake Formation**.

---

## Project Contribution

This was completed as a **Group 8 academic project** for Cloud and Big Data Analytics in the MBA Business Analytics programme, Semester III.

**Harshad Malgonde served as Group Leader and completed the end-to-end technical implementation**, including:

- Cloud architecture design and AWS service integration.
- Python-based bus and traffic-signal telemetry simulation.
- S3/SQS ingestion and Lambda/Glue ETL orchestration.
- Athena SQL table definitions and analytics enrichment.
- Window-function-based driving-event calculations and Haversine signal-proximity analysis.
- Python batch loading into Amazon RDS for SQL Server.
- Power BI data modelling and the four-layer dashboard.
- Project report and technical documentation.

---

## Security & Data Handling

Before publishing or re-publishing this repository:

- Keep all `.pem` and `.key` files out of Git.
- Keep `.env` and real credentials out of Git; publish only `.env.example` with placeholder values.
- Do not expose AWS account identifiers, RDS endpoints, usernames, passwords, tokens, or private connection strings.
- Do not upload raw telemetry dumps or other data files that are not required for the demonstration.
- Confirm that screenshots, reports, and dashboard exports do not expose credentials or private identifiers.

The `.gitignore` file is intended to exclude sensitive configuration and local artefacts. Review the staged changes before every push.

---

## Author

**Harshad Malgonde**  
MBA Business Analytics · MIT World Peace University (MIT-WPU), Pune

---

*Academic project using simulated fleet and traffic-signal telemetry. PMPML is referenced as the public-transit context for the scenario; this repository is not an official PMPML system or operational dataset.*