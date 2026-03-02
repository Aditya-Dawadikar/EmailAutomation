import os
from typing import Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def _get_client():
    aws_region = os.getenv("AWS_REGION")
    aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
    session = boto3.session.Session()
    return session.client(
        "s3",
        region_name=aws_region,
        aws_access_key_id=aws_access_key,
        aws_secret_access_key=aws_secret,
    )


def generate_presigned_put(bucket: str, key: str, expires_in: int = 3600) -> str:
    """Return a presigned PUT URL for uploading an object to S3."""
    client = _get_client()
    try:
        return client.generate_presigned_url(
            "put_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=expires_in
        )
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"Failed to generate presigned URL: {e}")


def download_object(bucket: str, key: str, local_path: str) -> None:
    """Download S3 object to local path. Creates parent dirs as needed."""
    client = _get_client()
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    try:
        client.download_file(bucket, key, local_path)
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"Failed to download s3://{bucket}/{key}: {e}")


def upload_fileobj(bucket: str, key: str, fileobj) -> None:
    """Upload a file-like object to S3 at the given key."""
    client = _get_client()
    try:
        client.upload_fileobj(fileobj, bucket, key)
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"Failed to upload to s3://{bucket}/{key}: {e}")


def generate_presigned_get(bucket: str, key: str, expires_in: int = 3600) -> str:
    """Return a presigned GET URL for downloading an object from S3."""
    client = _get_client()
    try:
        return client.generate_presigned_url(
            "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=expires_in
        )
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"Failed to generate presigned GET URL: {e}")
