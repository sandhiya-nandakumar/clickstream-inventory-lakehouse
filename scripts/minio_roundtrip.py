"""Verify MinIO upload/download without touching project data."""
import hashlib
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from minio import Minio
from minio.error import S3Error

from src.config import get_settings


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    settings = get_settings()
    if not settings.minio_access_key or not settings.minio_secret_key:
        print("BLOCKED: set MINIO_ROOT_USER and MINIO_ROOT_PASSWORD in .env")
        return 2
    health_url = f"http://{settings.minio_endpoint}/minio/health/ready"
    try:
        with urllib.request.urlopen(health_url, timeout=3) as response:
            if response.status != 200:
                print(f"BLOCKED: MinIO health returned HTTP {response.status}")
                return 2
    except (OSError, urllib.error.URLError) as exc:
        print(f"BLOCKED: MinIO is not healthy at {health_url}: {exc}")
        return 2

    client = Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    bucket = f"lakehouse-it-{uuid.uuid4().hex[:16]}"
    bucket_created = False
    object_name = "isolated-roundtrip/daily_metrics.parquet"
    source = Path("data/gold/daily_metrics.parquet")
    if not source.exists():
        raise SystemExit("Gold verification file is missing")

    try:
        client.make_bucket(bucket)
        bucket_created = True
        client.fput_object(bucket, object_name, str(source))
        with tempfile.TemporaryDirectory(prefix="lakehouse-minio-check-") as temp_dir:
            downloaded = Path(temp_dir) / "downloaded.parquet"
            client.fget_object(bucket, object_name, str(downloaded))
            names = [
                item.object_name
                for item in client.list_objects(bucket, recursive=True)
            ]
            original_hash = sha256(source)
            downloaded_hash = sha256(downloaded)
            print(f"health=HTTP 200")
            print(f"object_count={len(names)}")
            print(f"source_sha256={original_hash}")
            print(f"download_sha256={downloaded_hash}")
            if names != [object_name] or original_hash != downloaded_hash:
                print("ROUND_TRIP=FAIL")
                return 1
            print("ROUND_TRIP=PASS")
            return 0
    except S3Error as exc:
        print(f"MINIO_OPERATION_FAILED: code={exc.code}; message={exc.message}")
        return 1
    finally:
        if bucket_created:
            client.remove_object(bucket, object_name)
            client.remove_bucket(bucket)


if __name__ == "__main__":
    raise SystemExit(main())
