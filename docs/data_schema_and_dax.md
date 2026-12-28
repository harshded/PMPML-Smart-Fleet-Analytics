# Data Dictionary, Star Schema & Power BI Blueprint

> **Data Notice:** All telemetry tables and KPIs reflect **simulated** IoT fleet data modeled for Pune's public bus network (2,000 buses: 1,500 CNG + 500 Electric; 100 traffic signals). They do not represent live or proprietary PMPML operational records.

---

## 1. Raw Telemetry Schemas (Amazon S3 / Athena)

### `pmpml_db.bus_telemetry_clean`
| Column | Athena Type | Description |
|---|---|---|
| `record_id` | `string` | UUID for each simulated ping |
| `timestamp` | `bigint` | Epoch milliseconds |
| `bus_vin` | `string` | Vehicle identifier (`PMPML-C0001`..`C1500`, `PMPML-E1501`..`E2000`) |
| `fuel_type` | `string` | `CNG` or `Electric` |
| `route_id` | `string` | Assigned route (`R-10`, `R-12`, `R-20`, `R-42`, `R-100`) |
| `latitude` / `longitude` | `double` | Simulated GPS coordinates within Pune bounding box |
| `speed_kmh` | `double` | Instantaneous speed (`0`–`60` km/h) |
| `odo_reading_km` | `double` | Cumulative odometer reading |
| `distance_km` | `double` | Distance increment since previous interval |
| `vibration_score` | `double` | `1.0`–`3.0` normal; 5% chance of `8.0`–`10.0` spike |
| `engine_temp_c` | `double` | CNG engine temperature (`70`–`95` °C; `0` for EV) |
| `battery_soc_pct` | `double` | EV state of charge (`10`–`95`%; `0` for CNG) |
| `fuel_flow_rate_lpm` | `double` | CNG fuel flow rate (L/min; `0` for EV) |
| `power_draw_kw` | `double` | EV power draw (kW; `0` for CNG) |

### `pmpml_db.signal_telemetry_clean`
| Column | Athena Type | Description |
|---|---|---|
| `signal_id` | `string` | Intersection identifier (`SIGNAL-001`..`SIGNAL-100`) |
| `current_phase` | `string` | `Red`, `Amber`, or `Green` |
| `time_remaining_sec` | `int` | Countdown to next phase transition |
| `gps_lat` / `gps_lon` | `double` | Intersection GPS coordinates |
| `timestamp` | `bigint` | Epoch milliseconds |

---

## 2. Enriched Analytics Fact Table (`enriched_analytics`)

Produced by `sql/02_enriched_analytics_ctas.sql` (Parquet in S3) and loaded into `dbo.enriched_analytics` (Amazon RDS SQL Server).

| Derived Column | Formula / SQL Logic |
|---|---|
| `event_time` | `from_unixtime(b.timestamp / 1000)` |
| `maintenance_risk_score` | CNG: `(vibration_score * 8) + (engine_temp_c * 0.4)`; Electric: `100 - (battery_soc_pct * 0.1)` |
| `acceleration_rate` | `(speed_kmh - LAG(speed_kmh, 1) OVER (PARTITION BY bus_vin ORDER BY timestamp)) / 3.6` |
| `hard_braking_flag` | `1` if speed drop between consecutive pings `< -5 km/h`, else `0` |
| `distance_to_signal_km` | Haversine great-circle formula (`6371 * 2 * ASIN(SQRT(...))`) joined within `±0.01°` lat/lon box |

### Conceptual Power BI Star Schema
The report documentation defines a star-schema design centering on `enriched_analytics` alongside `dim_bus`, `dim_signal`, and `dim_route` dimensions (the shipped `.pbix` exposes the curated `enriched_analytics` table paired with a dedicated `_Key_Measures` measure table).

---

## 3. Verified 4-Page Power BI Dashboard Map

| Page | Visual Count | Visual Types | Key `_Key_Measures` & Fields |
|---|---:|---|---|
| **1. Descriptive Analytics** | 14 | 5 KPI cards, 1 map, 1 donut, 1 column, 1 line, 2 slicers, 2 textboxes, 1 logo | `Total Buses`, `Average Speed (Km/h)`, `Average Engine Temperature`, `Avg Battery SOC(%)`, `Average Maintenance Risk`, `Fleet Health Status`, Route & Fuel slicers |
| **2. Diagnostic Analytics** | 6 | 2 scatter plots, 1 column, 1 slicer, 1 textbox, 1 logo | `engine_temp_c` vs. risk, `vibration_score` vs. risk, `Hard Braking Events` by Route, `High Risk Buses` |
| **3. Predictive Analytics** | 7 | 3 gauges, 1 donut, 1 line, 1 textbox, 1 logo | `High Risk Buses`, `Moderate Risk Buses`, `Low Risk Buses`, `Average Maintenance Risk` trend by route |
| **4. Prescriptive Analytics** | 4 | 1 Recommendation Matrix table, 1 area chart, 1 textbox, 1 logo | `Prescribed Action`, `Average Distance to Signal (m)`, `Hard Braking Events`, `bus_vin`, `current_phase`, `route_id` |

---

## 4. Lightweight GitHub Assets Status

Because `PMPML_Smart_Fleet_Analytics.pbix` is ~50.5 MB (excluded via `.gitignore`), lightweight assets are prepared for GitHub:

1. **4 PNG screenshots (DONE — staged in `assets/`):**
   - `assets/01_descriptive_overview.png`
   - `assets/02_diagnostic_root_cause.png`
   - `assets/03_predictive_risk_alerts.png`
   - `assets/04_prescriptive_actions.png`
2. **Optional `.pbit` template export:** Open the `.pbix` in Power BI Desktop → `File → Export → Power BI template` → save as `powerbi/PMPML_Smart_Fleet_Analytics.pbit` (removes embedded data cache while keeping all layouts, queries, and DAX).
3. **Never** check in real RDS connection credentials inside `.pbit` parameters—verify the server parameter is blank or placeholder text before saving.
