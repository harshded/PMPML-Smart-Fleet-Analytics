-- =====================================================================
-- 03_unload_rds_export.sql
-- Amazon Athena UNLOAD exporting the 19 enriched columns to S3 CSV
-- for streaming ingestion into Amazon RDS (SQL Server) via
-- src/load_to_rds_flexible.py.
-- Replace <YOUR_S3_BUCKET> with your own S3 bucket name before running.
-- =====================================================================

UNLOAD (
    SELECT
        CAST(bus_vin AS VARCHAR)                AS bus_vin,
        CAST(event_time AS VARCHAR)             AS event_time,
        CAST(route_id AS VARCHAR)               AS route_id,
        CAST(fuel_type AS VARCHAR)              AS fuel_type,
        CAST(bus_lat AS VARCHAR)                AS bus_lat,
        CAST(bus_lon AS VARCHAR)                AS bus_lon,
        CAST(speed_kmh AS VARCHAR)              AS speed_kmh,
        CAST(vibration_score AS VARCHAR)        AS vibration_score,
        CAST(engine_temp_c AS VARCHAR)          AS engine_temp_c,
        CAST(battery_soc_pct AS VARCHAR)        AS battery_soc_pct,
        CAST(fuel_flow_rate_lpm AS VARCHAR)     AS fuel_flow_rate_lpm,
        CAST(power_draw_kw AS VARCHAR)          AS power_draw_kw,
        CAST(maintenance_risk_score AS VARCHAR) AS maintenance_risk_score,
        CAST(acceleration_rate AS VARCHAR)      AS acceleration_rate,
        CAST(hard_braking_flag AS VARCHAR)      AS hard_braking_flag,
        CAST(distance_to_signal_km AS VARCHAR)  AS distance_to_signal_km,
        CAST(signal_id AS VARCHAR)              AS signal_id,
        CAST(current_phase AS VARCHAR)          AS current_phase,
        CAST(time_remaining_sec AS VARCHAR)     AS time_remaining_sec
    FROM pmpml_db.enriched_analytics
)
TO 's3://<YOUR_S3_BUCKET>/sqlserver_export_csv/'
WITH (
    format = 'TEXTFILE',
    field_delimiter = ','
);
