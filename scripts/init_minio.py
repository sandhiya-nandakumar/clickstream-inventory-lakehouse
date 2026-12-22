"""Initialize MinIO buckets from environment variables."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from minio import Minio

from src.config import get_settings


def main() -> None:
    settings = get_settings()
    if not settings.minio_access_key or not settings.minio_secret_key:
        raise SystemExit("Set MINIO_ROOT_USER and MINIO_ROOT_PASSWORD before initialization.")
    client = Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    buckets = (
        settings.minio_bronze_bucket,
        settings.minio_silver_bucket,
        settings.minio_gold_bucket,
        settings.minio_iceberg_bucket,
        "lakehouse-reports",
        "lakehouse-data-quality",
    )
    for bucket in buckets:
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
            print(f"Created bucket: {bucket}")
        else:
            print(f"Bucket exists: {bucket}")


if __name__ == "__main__":
    main()
