-- =====================================================================
-- 01_external_tables.sql
-- Amazon Athena external table definitions for raw simulated telemetry
-- Replace <YOUR_S3_BUCKET> with your own S3 bucket name before running.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS pmpml_db;

-- Bus Telemetry (Raw newline-delimited JSON)
CREATE EXTERNAL TABLE IF NOT EXISTS pmpml_db.bus_telemetry_clean (
    record_id          string,
    timestamp          bigint,
    bus_vin            string,
    fuel_type          string,
    route_id           string,
    latitude           double,
    longitude          double,
    speed_kmh          double,
    odo_reading_km     double,
    distance_km        double,
    vibration_score    double,
    engine_temp_c      double,
    battery_soc_pct    double,
    fuel_flow_rate_lpm double,
    power_draw_kw      double
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://<YOUR_S3_BUCKET>/raw/bus_telemetry/';

-- Traffic Signal Telemetry (Raw newline-delimited JSON)
CREATE EXTERNAL TABLE IF NOT EXISTS pmpml_db.signal_telemetry_clean (
    signal_id          string,
    current_phase      string,
    time_remaining_sec int,
    gps_lat            double,
    gps_lon            double,
    timestamp          bigint
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://<YOUR_S3_BUCKET>/raw/signal_telemetry/';
