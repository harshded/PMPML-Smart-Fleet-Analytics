# Gemini Notebook (NotebookLM) Upload Pack — PMPML Smart Fleet Analytics

Use this curated pack to ground your interview prep, verify technical claims, and generate portfolio/LinkedIn summaries without exposing secrets or unverified assumptions.

## Safe Files to Upload (Sanitized Staging Folder Only)
- [ ] `README.md`
- [ ] `docs/data_schema_and_dax.md`
- [ ] `src/pmpml_generator.py`
- [ ] `src/signal_telemetry_generator.py`
- [ ] `src/lambda_etl_coordinator.py`
- [ ] `src/load_to_rds_flexible.py`
- [ ] `sql/01_external_tables.sql`
- [ ] `sql/02_enriched_analytics_ctas.sql`
- [ ] `sql/03_unload_rds_export.sql`
- [ ] `sql/04_rds_sqlserver_schema.sql`

## Do NOT Upload
- Any SSH private key files (`*.pem` / `*.key`) in the original course folder
- Original `PMPML Smart Fleet Analytics _CBDA_Group_8.docx` / `.pdf` (contains unredacted S3 bucket account ID, RDS endpoint, sample password, and teammate names/PRNs)
- Original `Sem 3\DAP\Python practical\ex.sql` (contains unredacted S3 bucket URI)
- `PMPML_Smart_Fleet_Analytics.pbix` (50.5 MB binary)

## 4 Grounding Prompts for Gemini Notebook
1. **Claim Verification:** *"List every quantitative metric mentioned in the uploaded sources and flag which ones come from simulation parameters versus actual runtime outcomes. Flag any claim that shouldn't be presented as live PMPML production data."*
2. **SQL Deep-Dive Q&A:** *"Generate 5 technical SQL interview questions a hiring manager would ask about `sql/02_enriched_analytics_ctas.sql` (focus on `LAG()`, partitioning, Haversine join cost, and Parquet bucketing), along with concise answers."*
3. **Architecture Trade-offs:** *"Explain why this pipeline uses SQS + Lambda + Glue + Athena + RDS SQL Server instead of direct EC2-to-RDS inserts, and describe the single biggest production upgrade path (e.g., AWS IoT Core + Kinesis + SageMaker)."*
4. **60-Second Elevator Pitch:** *"Write a tight 60-second spoken walkthrough covering: Business Problem → Simulated Architecture → Athena SQL Enrichment → 4-Layer Power BI Dashboard → Honest Limitation."*
