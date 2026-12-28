"""
AWS Lambda ETL Coordinator for PMPML Smart Fleet Analytics.

Triggered by Amazon SQS messages generated upon raw telemetry uploads to S3.
Extracts S3 object keys and launches the configured AWS Glue ETL job.
"""

import json
import os

import boto3

REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")
GLUE_JOB_NAME = os.getenv("GLUE_JOB_NAME", "PMPML-Glue-ETL")

glue_client = boto3.client("glue", region_name=REGION)


def lambda_handler(event: dict, context) -> dict:
    """Process SQS batch events and trigger the AWS Glue ETL job."""
    s3_keys_to_process = []

    for record in event.get("Records", []):
        try:
            message_body = json.loads(record["body"])
            s3_key = message_body.get("S3Key")
            if s3_key:
                s3_keys_to_process.append(s3_key)
                print(f"Received SQS trigger for S3 file: {s3_key}")
        except json.JSONDecodeError:
            print(f"Warning: could not decode SQS message body: {record.get('body')}")
            continue

    if s3_keys_to_process:
        job_payload = {
            "JobName": GLUE_JOB_NAME,
            "InputFiles": s3_keys_to_process,
            "TargetBucket": S3_BUCKET_NAME,
        }
        print(f"Glue Job Payload: {json.dumps(job_payload, indent=2)}")

        try:
            response = glue_client.start_job_run(
                JobName=GLUE_JOB_NAME,
                Arguments={"--input_files": json.dumps(s3_keys_to_process)},
            )
            print(f"Glue Job triggered successfully: JobRunId={response['JobRunId']}")
        except Exception as exc:
            print(f"ERROR triggering Glue job: {exc}")
            raise
    else:
        print("No valid S3 keys found in SQS event.")

    return {
        "statusCode": 200,
        "body": json.dumps(
            {"message": f"Processed {len(s3_keys_to_process)} S3 triggers."}
        ),
    }
