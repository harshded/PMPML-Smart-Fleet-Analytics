"""
Pune Traffic Signal Telemetry Generator (Simulated IoT Stream).

Simulates 100 traffic signal intersections across Pune GPS bounds,
transitions signal phases (Red -> Green -> Amber -> Red), uploads
newline-delimited JSON batches to Amazon S3, and publishes SQS events.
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

NUM_SIGNALS = 100
SIGNAL_INTERVAL = 5  # seconds
LAT_RANGE = (18.45, 18.65)
LON_RANGE = (73.75, 73.95)


def init_aws_clients():
    """Initialize S3 and SQS clients using standard AWS credential resolution."""
    if not S3_BUCKET_NAME:
        raise ValueError("S3_BUCKET_NAME environment variable must be set.")
    s3_client = boto3.client("s3", region_name=REGION)
    sqs_client = boto3.client("sqs", region_name=REGION)
    sqs_url = sqs_client.get_queue_url(QueueName=SQS_QUEUE_NAME)["QueueUrl"]
    return s3_client, sqs_client, sqs_url


def create_signal_map() -> dict:
    """Create initial simulated state for 100 Pune traffic signals."""
    signals = {}
    for i in range(1, NUM_SIGNALS + 1):
        sig_id = f"SIGNAL-{i:03d}"
        signals[sig_id] = {
            "gps_lat": round(random.uniform(*LAT_RANGE), 6),
            "gps_lon": round(random.uniform(*LON_RANGE), 6),
            "current_phase": random.choice(["Red", "Amber", "Green"]),
            "time_remaining_sec": random.randint(5, 90),
        }
    return signals


def update_signal_state(state: dict) -> dict:
    """Advance signal countdown and transition Red -> Green -> Amber -> Red."""
    if state["time_remaining_sec"] <= 0:
        if state["current_phase"] == "Red":
            state["current_phase"] = "Green"
            state["time_remaining_sec"] = random.randint(30, 90)
        elif state["current_phase"] == "Green":
            state["current_phase"] = "Amber"
            state["time_remaining_sec"] = random.randint(3, 5)
        else:
            state["current_phase"] = "Red"
            state["time_remaining_sec"] = random.randint(30, 90)
    else:
        state["time_remaining_sec"] -= SIGNAL_INTERVAL
    return state


def simulate_signal_telemetry(signals: dict) -> list:
    """Generate one batch of signal telemetry records."""
    telemetry_batch = []
    now_ms = int(time.time() * 1000)
    for sig_id, state in signals.items():
        update_signal_state(state)
        telemetry_batch.append(
            {
                "signal_id": sig_id,
                "current_phase": state["current_phase"],
                "time_remaining_sec": state["time_remaining_sec"],
                "gps_lat": state["gps_lat"],
                "gps_lon": state["gps_lon"],
                "timestamp": now_ms,
            }
        )
    return telemetry_batch


def publish_batch_to_s3(s3_client, sqs_client, sqs_url: str, signal_data_batch: list) -> None:
    """Upload newline-delimited JSON batch to S3 and send SQS trigger."""
    current_time_str = time.strftime("%Y%m%d/%H%M%S")
    s3_key = f"raw/signal_telemetry/signal_data_{current_time_str}_{uuid.uuid4()}.json"
    try:
        body_content = "\n".join(json.dumps(r) for r in signal_data_batch)
        s3_client.put_object(Bucket=S3_BUCKET_NAME, Key=s3_key, Body=body_content)
        sqs_client.send_message(
            QueueUrl=sqs_url,
            MessageBody=json.dumps({"S3Bucket": S3_BUCKET_NAME, "S3Key": s3_key}),
        )
        print(f"Uploaded {len(signal_data_batch)} signal records to s3://{S3_BUCKET_NAME}/{s3_key}")
    except Exception as exc:
        print(f"ERROR uploading signal batch: {exc}")


def main() -> None:
    try:
        s3_client, sqs_client, sqs_url = init_aws_clients()
    except Exception as exc:
        print(f"FATAL ERROR initializing AWS clients: {exc}")
        sys.exit(1)

    signals = create_signal_map()
    print("--- Starting Signal Telemetry Generator (Simulated, Pune) ---")
    batch_count = 0
    try:
        while MAX_BATCHES == 0 or batch_count < MAX_BATCHES:
            batch = simulate_signal_telemetry(signals)
            publish_batch_to_s3(s3_client, sqs_client, sqs_url, batch)
            batch_count += 1
            time.sleep(SIGNAL_INTERVAL)
    except KeyboardInterrupt:
        print("\n--- Signal Generator stopped by user ---")


if __name__ == "__main__":
    main()
