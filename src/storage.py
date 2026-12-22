"""Optional MinIO and local-filesystem storage operations."""
from pathlib import Path

from src.config import get_settings


def list_local_files(prefix: Path) -> list[Path]:
    if not prefix.exists():
        return []
    return sorted(path for path in prefix.rglob("*") if path.is_file())


def upload_directory(local_directory: Path, bucket: str) -> dict:
    if not local_directory.exists():
        return {
            "status": "SKIPPED",
            "reason": "local directory does not exist",
            "bucket": bucket,
            "objects": [],
            "skipped_existing": [],
        }
    if not local_directory.is_dir():
        raise NotADirectoryError(f"Not a local directory: {local_directory}")
    files = list_local_files(local_directory)
    if not files:
        return {
            "status": "EMPTY",
            "reason": "local directory contains no files",
            "bucket": bucket,
            "objects": [],
            "skipped_existing": [],
        }

    settings = get_settings()
    if not settings.minio_access_key or not settings.minio_secret_key:
        return {"status": "BLOCKED", "reason": "MinIO credentials are not configured", "bucket": bucket}
    try:
        from minio import Minio
        from minio.error import S3Error
    except ImportError:
        return {"status": "BLOCKED", "reason": "minio package is not installed", "bucket": bucket}
    client = Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)
    uploaded = []
    skipped_existing = []
    for path in files:
        object_name = path.relative_to(local_directory).as_posix()
        try:
            client.stat_object(bucket, object_name)
        except S3Error as exc:
            if exc.code not in ("NoSuchKey", "NoSuchObject"):
                raise
        else:
            skipped_existing.append(object_name)
            continue
        client.fput_object(bucket, object_name, str(path))
        uploaded.append(object_name)
    return {
        "status": "COMPLETED",
        "bucket": bucket,
        "objects": uploaded,
        "skipped_existing": skipped_existing,
    }


def download_object(bucket: str, object_name: str, destination: Path) -> Path:
    settings = get_settings()
    from minio import Minio

    client = Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    client.fget_object(bucket, object_name, str(destination))
    return destination


def list_objects(bucket: str) -> list[str]:
    settings = get_settings()
    from minio import Minio

    client = Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    return [obj.object_name for obj in client.list_objects(bucket, recursive=True)]
