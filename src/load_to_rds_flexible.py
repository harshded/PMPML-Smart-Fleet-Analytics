"""
Streaming S3-to-Amazon RDS (SQL Server) Batch Loader.

Reads gzip-compressed Athena UNLOAD exports from Amazon S3 in streaming
chunks (5,000 rows per batch) and bulk-inserts them into dbo.enriched_analytics
via pyodbc fast_executemany.
"""

import gzip
import io
import os
import sys

import boto3
import pandas as pd
import pyodbc
from dotenv import load_dotenv

load_dotenv()

# --- CONFIGURATION (via environment variables — never hardcode secrets) ---
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET_NAME", "")
S3_PREFIX = os.getenv("S3_EXPORT_PREFIX", "sqlserver_export_csv/")

RDS_SERVER = os.getenv("RDS_SERVER", "")
RDS_DATABASE = os.getenv("RDS_DATABASE", "PMPML")
RDS_USERNAME = os.getenv("RDS_USERNAME", "")
RDS_PASSWORD = os.getenv("RDS_PASSWORD", "")

BATCH_SIZE = 5000

COLUMNS = [
    "bus_vin",
    "event_time",
    "route_id",
    "fuel_type",
    "bus_lat",
    "bus_lon",
    "speed_kmh",
    "vibration_score",
    "engine_temp_c",
    "battery_soc_pct",
    "fuel_flow_rate_lpm",
    "power_draw_kw",
    "maintenance_risk_score",
    "acceleration_rate",
    "hard_braking_flag",
    "distance_to_signal_km",
    "signal_id",
    "current_phase",
    "time_remaining_sec",
]


def validate_config() -> None:
    missing = [
        name
        for name, val in [
            ("S3_BUCKET_NAME", S3_BUCKET),
            ("RDS_SERVER", RDS_SERVER),
            ("RDS_USERNAME", RDS_USERNAME),
            ("RDS_PASSWORD", RDS_PASSWORD),
        ]
        if not val
    ]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")


def main() -> None:
    try:
        validate_config()
    except ValueError as exc:
        print(f"CONFIGURATION ERROR: {exc}")
        sys.exit(1)

    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={RDS_SERVER};DATABASE={RDS_DATABASE};"
        f"UID={RDS_USERNAME};PWD={RDS_PASSWORD};"
        f"Encrypt=yes;TrustServerCertificate=no;"
    )

    s3 = boto3.client("s3", region_name=AWS_REGION)
    response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix=S3_PREFIX)
    files = [
        obj["Key"]
        for obj in response.get("Contents", [])
        if not obj["Key"].endswith("/")
    ]

    if not files:
        print("No files found in S3. Run Athena UNLOAD (sql/03_unload_rds_export.sql) first.")
        return

    print(f"Found {len(files)} file(s). Beginning streaming RDS import...")

    safe_columns = ", ".join(f"[{col}]" for col in COLUMNS)
    placeholders = ", ".join(["?"] * len(COLUMNS))
    insert_query = (
        f"INSERT INTO dbo.enriched_analytics ({safe_columns}) VALUES ({placeholders})"
    )

    total_inserted = 0
    with pyodbc.connect(conn_str) as conn:
        cursor = conn.cursor()
        cursor.fast_executemany = True

        for key in files:
            print(f"Processing {key}")
            obj = s3.get_object(Bucket=S3_BUCKET, Key=key)
            stream = obj["Body"]
            try:
                with gzip.GzipFile(fileobj=stream, mode="rb") as gz:
                    reader = pd.read_csv(
                        io.TextIOWrapper(gz, encoding="utf-8"),
                        chunksize=BATCH_SIZE,
                        names=COLUMNS,
                        header=None,
                    )
                    for chunk in reader:
                        chunk = chunk.where(pd.notnull(chunk), None)
                        cursor.executemany(insert_query, chunk.values.tolist())
                        conn.commit()
                        total_inserted += len(chunk)
                        print(f"Inserted {total_inserted:,} rows so far...")
            except Exception as exc:
                print(f"Warning: skipping {key} due to error: {exc}")
                continue

    print(f"Done! Inserted {total_inserted:,} total rows into {RDS_DATABASE}.dbo.enriched_analytics.")


if __name__ == "__main__":
    main()
