import os
import socket
import subprocess
import sys
import uuid
import hashlib
from urllib.parse import urlsplit

import pytest
from minio import Minio
import pyarrow as pa
import pyarrow.parquet as pq
from src.config import get_settings
from src.storage import download_object, list_objects, upload_directory

pytestmark = pytest.mark.integration


def test_minio_upload_download_round_trip(tmp_path):
    settings = get_settings()
    endpoint = os.getenv("MINIO_ENDPOINT") or settings.minio_endpoint
    access_key = os.getenv("MINIO_ROOT_USER") or settings.minio_access_key
    secret_key = os.getenv("MINIO_ROOT_PASSWORD") or settings.minio_secret_key
    if not access_key or not secret_key:
        pytest.skip("MinIO credentials are not configured")
    host, _, port_value = endpoint.partition(":")
    try:
        with socket.create_connection((host, int(port_value or 9000)), timeout=2):
            pass
    except OSError as exc:
        pytest.skip(f"MinIO is unavailable at {endpoint}: {exc}")
    client = Minio(
        endpoint,
        access_key=access_key,
        secret_key=secret_key,
        secure=settings.minio_secure,
    )
    bucket = f"lakehouse-it-{uuid.uuid4().hex[:16]}"
    source = tmp_path / "source.bin"
    downloaded = tmp_path / "downloaded.bin"
    payload = b"minio isolated integration check\n"
    source.write_bytes(payload)
    created = False
    try:
        client.make_bucket(bucket)
        created = True
        client.fput_object(bucket, "test-object.bin", str(source))
        client.fget_object(bucket, "test-object.bin", str(downloaded))
        assert downloaded.read_bytes() == payload
        objects = list(client.list_objects(bucket, recursive=True))
        assert [obj.object_name for obj in objects] == ["test-object.bin"]
        assert hashlib.sha256(source.read_bytes()).digest() == hashlib.sha256(
            downloaded.read_bytes()
        ).digest()
    finally:
        if created:
            client.remove_object(bucket, "test-object.bin")
            client.remove_bucket(bucket)


def test_storage_helpers_skip_existing_objects_and_continue(tmp_path):
    settings = get_settings()
    endpoint = os.getenv("MINIO_ENDPOINT") or settings.minio_endpoint
    access_key = os.getenv("MINIO_ROOT_USER") or settings.minio_access_key
    secret_key = os.getenv("MINIO_ROOT_PASSWORD") or settings.minio_secret_key
    if not access_key or not secret_key:
        pytest.skip("MinIO credentials are not configured")
    host, _, port_value = endpoint.partition(":")
    try:
        with socket.create_connection((host, int(port_value or 9000)), timeout=2):
            pass
    except OSError as exc:
        pytest.skip(f"MinIO is unavailable at {endpoint}: {exc}")

    client = Minio(
        endpoint,
        access_key=access_key,
        secret_key=secret_key,
        secure=settings.minio_secure,
    )
    bucket = f"lakehouse-storage-it-{uuid.uuid4().hex[:16]}"
    source = tmp_path / "source"
    source.mkdir()
    original_a = b"keep existing object"
    (source / "a.txt").write_bytes(original_a)
    (source / "b.txt").write_bytes(b"first upload")
    try:
        first = upload_directory(source, bucket)
        assert first["status"] == "COMPLETED"
        assert first["objects"] == ["a.txt", "b.txt"]
        assert list_objects(bucket) == ["a.txt", "b.txt"]

        downloaded = tmp_path / "downloaded-a.txt"
        download_object(bucket, "a.txt", downloaded)
        assert downloaded.read_bytes() == original_a

        (source / "a.txt").write_bytes(b"must not replace remote content")
        (source / "c.txt").write_bytes(b"continue after existing object")
        second = upload_directory(source, bucket)
        assert second["status"] == "COMPLETED"
        assert second["objects"] == ["c.txt"]
        assert second["skipped_existing"] == ["a.txt", "b.txt"]

        download_object(bucket, "a.txt", downloaded)
        assert downloaded.read_bytes() == original_a
        assert list_objects(bucket) == ["a.txt", "b.txt", "c.txt"]
    finally:
        if client.bucket_exists(bucket):
            for item in client.list_objects(bucket, recursive=True):
                client.remove_object(bucket, item.object_name)
            client.remove_bucket(bucket)


def test_pyiceberg_catalog_reads_and_writes_minio_objects(tmp_path):
    settings = get_settings()
    endpoint = os.getenv("MINIO_ENDPOINT") or settings.minio_endpoint
    access_key = os.getenv("MINIO_ROOT_USER") or settings.minio_access_key
    secret_key = os.getenv("MINIO_ROOT_PASSWORD") or settings.minio_secret_key
    if not access_key or not secret_key:
        pytest.skip("MinIO credentials are not configured")
    parsed = urlsplit(endpoint if "://" in endpoint else f"http://{endpoint}")
    try:
        with socket.create_connection(
            (parsed.hostname or "localhost", parsed.port or 9000), timeout=2
        ):
            pass
    except OSError as exc:
        pytest.skip(f"MinIO is unavailable at {endpoint}: {exc}")

    client = Minio(
        parsed.netloc,
        access_key=access_key,
        secret_key=secret_key,
        secure=settings.minio_secure,
    )
    bucket = f"lakehouse-iceberg-it-{uuid.uuid4().hex[:16]}"
    data = tmp_path / "data"
    source = data / "gold" / "daily_metrics.parquet"
    source.parent.mkdir(parents=True)
    pq.write_table(
        pa.table({"event_date": ["2026-01-01"], "total_events": [1]}),
        source,
    )
    created = False
    try:
        client.make_bucket(bucket)
        created = True
        project_root = __import__("pathlib").Path(__file__).resolve().parents[2]
        env = dict(os.environ)
        env["PYTHONPATH"] = str(project_root)
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.iceberg_lakehouse",
                "--data",
                str(data),
                "--storage",
                "minio",
                "--bucket",
                bucket,
            ],
            cwd=project_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert completed.returncode == 0, completed.stderr
        assert "rows=1" in completed.stdout
        objects = list(client.list_objects(bucket, recursive=True))
        assert any("/data/" in item.object_name for item in objects)
        assert any("/metadata/" in item.object_name for item in objects)
    finally:
        if created:
            for item in client.list_objects(bucket, recursive=True):
                client.remove_object(bucket, item.object_name)
            client.remove_bucket(bucket)
