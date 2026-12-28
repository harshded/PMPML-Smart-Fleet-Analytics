-- =====================================================================
-- 02_enriched_analytics_ctas.sql
-- Amazon Athena CTAS transformation producing Parquet-backed analytics:
--   1. Fuel-specific maintenance_risk_score (CNG vs. Electric)
--   2. Window-function acceleration_rate & hard_braking_flag via LAG()
--   3. Geospatial Haversine distance_to_signal_km proximity join
-- Replace <YOUR_S3_BUCKET> with your own S3 bucket name before running.
-- =====================================================================

CREATE TABLE pmpml_db.enriched_analytics
WITH (
    format = 'PARQUET',
    external_location = 's3://<YOUR_S3_BUCKET>/analytics/enriched/',
    bucketed_by = ARRAY['bus_vin'],
    bucket_count = 1
) AS
SELECT
    b.bus_vin,
    from_unixtime(b.timestamp / 1000) AS event_time,
    b.route_id,
    b.fuel_type,
    b.latitude AS bus_lat,
    b.longitude AS bus_lon,
    b.speed_kmh,
    b.vibration_score,
    b.engine_temp_c,
    b.battery_soc_pct,
    b.fuel_flow_rate_lpm,
    b.power_draw_kw,

    -- Fuel-specific heuristic maintenance risk score
    CASE
        WHEN b.fuel_type = 'CNG'
            THEN (COALESCE(b.vibration_score, 0) * 8) + (COALESCE(b.engine_temp_c, 0) * 0.4)
        WHEN b.fuel_type = 'Electric'
            THEN 100 - (COALESCE(b.battery_soc_pct, 100) * 0.1)
        ELSE 0
    END AS maintenance_risk_score,

    -- Acceleration (m/s^2 proxy across consecutive bus pings)
    (b.speed_kmh - LAG(b.speed_kmh, 1) OVER (PARTITION BY b.bus_vin ORDER BY b.timestamp)) / 3.6
        AS acceleration_rate,

    -- Hard-braking indicator (speed drop > 5 km/h between consecutive pings)
    CASE
        WHEN (b.speed_kmh - LAG(b.speed_kmh, 1) OVER (PARTITION BY b.bus_vin ORDER BY b.timestamp)) < -5
            THEN 1
        ELSE 0
    END AS hard_braking_flag,

    -- Great-circle distance (km) to nearby traffic signal using Haversine formula
    (
        6371 * 2 * ASIN(
            SQRT(
                POWER(SIN(RADIANS((b.latitude - s.gps_lat) / 2)), 2) +
                COS(RADIANS(b.latitude)) * COS(RADIANS(s.gps_lat)) *
                POWER(SIN(RADIANS((b.longitude - s.gps_lon) / 2)), 2)
            )
        )
    ) AS distance_to_signal_km,

    s.signal_id,
    s.current_phase,
    s.time_remaining_sec
FROM pmpml_db.bus_telemetry_clean AS b
LEFT JOIN pmpml_db.signal_telemetry_clean AS s
    ON ABS(b.latitude - s.gps_lat) < 0.01
   AND ABS(b.longitude - s.gps_lon) < 0.01;
