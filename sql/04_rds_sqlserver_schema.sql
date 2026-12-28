-- =====================================================================
-- 04_rds_sqlserver_schema.sql
-- Amazon RDS (SQL Server) target table & indexes supporting
-- src/load_to_rds_flexible.py and Power BI DirectQuery reporting.
-- =====================================================================

IF OBJECT_ID('dbo.enriched_analytics', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.enriched_analytics (
        bus_vin                 VARCHAR(50)   NOT NULL,
        event_time              DATETIME2     NULL,
        route_id                VARCHAR(20)   NULL,
        fuel_type               VARCHAR(20)   NULL,
        bus_lat                 FLOAT         NULL,
        bus_lon                 FLOAT         NULL,
        speed_kmh               FLOAT         NULL,
        vibration_score         FLOAT         NULL,
        engine_temp_c           FLOAT         NULL,
        battery_soc_pct         FLOAT         NULL,
        fuel_flow_rate_lpm      FLOAT         NULL,
        power_draw_kw           FLOAT         NULL,
        maintenance_risk_score  FLOAT         NULL,
        acceleration_rate       FLOAT         NULL,
        hard_braking_flag       TINYINT       NULL,
        distance_to_signal_km   FLOAT         NULL,
        signal_id               VARCHAR(30)   NULL,
        current_phase           VARCHAR(20)   NULL,
        time_remaining_sec      INT           NULL
    );
END;
GO

-- Indexing for Power BI DirectQuery latency optimization
CREATE INDEX IX_enriched_bus_time
    ON dbo.enriched_analytics (bus_vin, event_time);

CREATE INDEX IX_enriched_route_fuel
    ON dbo.enriched_analytics (route_id, fuel_type);
GO
