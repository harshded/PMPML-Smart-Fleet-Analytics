"""
PMPML Bus Telemetry Generator (Simulated IoT Stream — CNG + Electric Fleet).

Simulates 2,000 buses (1,500 CNG, 500 Electric) across Pune GPS bounds,
uploads newline-delimited JSON batches to Amazon S3, and publishes SQS
notifications to trigger downstream serverless ETL.
"""

import json
import os
import random
import sys
import time
import uuid

import boto3
from dotenv import load_dotenv

load_dotenv()

# --- 1. CONFIGURATION ---
REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")
SQS_QUEUE_NAME = os.getenv("SQS_QUEUE_NAME", "PMPML_TELEMETRY_QUEUE")
MAX_BATCHES = int(os.getenv("MAX_BATCHES", "0"))  # 0 = run continuously

NUM_BUSES = 2000
NUM_CNG = 1500
BUS_REPORT_INTERVAL = 3  # seconds between data bursts

# Pune GPS bounding box (approx.)
LAT_RANGE = (18.45, 18.65)
LON_RANGE = (73.75, 73.95)
ROUTES = ["R-10", "R-12", "R-20", "R-42", "R-100"]


def init_aws_clients():
    """Initialize S3 and SQS clients using standard AWS credential resolution."""
    if not S3_BUCKET_NAME:
        raise ValueError("S3_BUCKET_NAME environment variable must be set.")
    s3_client = boto3.client("s3", region_name=REGION)
    sqs_client = boto3.client("sqs", region_name=REGION)
    sqs_url = sqs_client.get_queue_url(QueueName=SQS_QUEUE_NAME)["QueueUrl"]
    return s3_client, sqs_client, sqs_url


def create_initial_state() -> dict:
    """Create initial simulated fleet state for 1,500 CNG and 500 EV buses."""
    fleet_state = {}
    for i in range(1, NUM_BUSES + 1):
        is_ev = i > NUM_CNG
        vin = f"PMPML-{'E' if is_ev else 'C'}{i:04d}"
        fleet_state[vin] = {
            "lat": round(random.uniform(*LAT_RANGE), 6),
            "lon": round(random.uniform(*LON_RANGE), 6),
            "route_id": random.choice(ROUTES),
            "fuel_type": "Electric" if is_ev else "CNG",
            "odo_reading_km": random.randint(10000, 150000),
            "base_vibration": random.uniform(1.0, 3.0),
            "battery_soc_pct": random.uniform(40, 95) if is_ev else 0.0,
            "engine_temp_c": (
                random.uniform(70.0, 85.0) if not is_ev else random.uniform(40.0, 60.0)
            ),
        }
    return fleet_state


def simulate_bus_telemetry(vin: str, state: dict) -> dict:
    """Advance one bus state by one telemetry interval and return its JSON record."""
    speed = round(random.uniform(0, 60), 2)

    # 5% probability of high-vibration event (pothole / sudden braking)
    vibration = random.uniform(1.0, 3.0)
    if random.random() < 0.05:
        vibration = round(random.uniform(8.0, 10.0), 2)

    if state["fuel_type"] == "CNG":
        fuel_flow_rate_lpm = round(random.uniform(0.2, 1.8), 3)
        power_draw_kw = 0.0
        engine_temp = round(random.uniform(70.0, 95.0), 2)
        battery_soc = 0.0
    else:
        fuel_flow_rate_lpm = 0.0
        power_draw_kw = round(random.uniform(10.0, 70.0), 3)
        engine_temp = 0.0
        battery_soc = round(random.uniform(10.0, 95.0), 2)

    distance_increment_km = round((speed / 3600) * BUS_REPORT_INTERVAL, 5)
    state["odo_reading_km"] += distance_increment_km
    state["lat"] += random.uniform(-0.0005, 0.0005)
    state["lon"] += random.uniform(-0.0005, 0.0005)

    return {
        "record_id": str(uuid.uuid4()),
        "timestamp": int(time.time() * 1000),
        "bus_vin": vin,
        "fuel_type": state["fuel_type"],
        "route_id": state["route_id"],
        "latitude": round(state["lat"], 6),
        "longitude": round(state["lon"], 6),
        "speed_kmh": speed,
        "odo_reading_km": round(state["odo_reading_km"], 3),
        "distance_km": distance_increment_km,
        "vibration_score": round(vibration, 2),
        "engine_temp_c": engine_temp,
        "battery_soc_pct": battery_soc,
        "fuel_flow_rate_lpm": fuel_flow_rate_lpm,
        "power_draw_kw": power_draw_kw,
    }


def publish_batch_to_s3(s3_client, sqs_client, sqs_url: str, records: list) -> int:
    """Upload newline-delimited JSON batch to S3 and notify SQS."""
    current_time_str = time.strftime("%Y%m%d/%H%M%S")
    s3_key = f"raw/bus_telemetry/pmpml_telemetry_{current_time_str}_{uuid.uuid4()}.json"
    try:
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=s3_key,
            Body="\n".join(json.dumps(r) for r in records),
        )
        sqs_client.send_message(
            QueueUrl=sqs_url,
            MessageBody=json.dumps({"S3Bucket": S3_BUCKET_NAME, "S3Key": s3_key}),
        )
        print(f"Uploaded {len(records)} bus records to s3://{S3_BUCKET_NAME}/{s3_key}")
        return len(records)
    except Exception as exc:
        print(f"ERROR during S3/SQS publish: {exc}")
        return 0


def main() -> None:
    try:
        s3_client, sqs_client, sqs_url = init_aws_clients()
    except Exception as exc:
        print(f"FATAL ERROR initializing AWS clients: {exc}")
        sys.exit(1)

    fleet_state = create_initial_state()
    print("--- Starting PMPML Bus Telemetry Generator (Simulated CNG + EV, Pune) ---")
    batch_count = 0
    try:
        while MAX_BATCHES == 0 or batch_count < MAX_BATCHES:
            batch = [
                simulate_bus_telemetry(vin, state) for vin, state in fleet_state.items()
            ]
            total_published = publish_batch_to_s3(s3_client, sqs_client, sqs_url, batch)
            batch_count += 1
            print(f"Batch #{batch_count} | Time: {time.strftime('%H:%M:%S')} | Records: {total_published}")
            time.sleep(BUS_REPORT_INTERVAL)
    except KeyboardInterrupt:
        print("\n--- Generator stopped by user. ---")


if __name__ == "__main__":
    main()
