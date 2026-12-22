"""Create and verify a local PyIceberg SQL-catalog table for Gold data."""
import argparse
from pathlib import Path

import pyarrow.parquet as pq
import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog
from pyiceberg.types import StringType

from src.config import get_settings


def create_catalog(data: Path, storage: str, bucket: str | None = None) -> SqlCatalog:
    data.mkdir(parents=True, exist_ok=True)
    if storage == "local":
        warehouse = data / "warehouse"
        warehouse.mkdir(parents=True, exist_ok=True)
        return SqlCatalog(
            "lakehouse",
            uri=f"sqlite:///{(data / 'iceberg.db').as_posix()}",
            warehouse=warehouse.as_posix(),
        )

    settings = get_settings()
    if not settings.minio_access_key or not settings.minio_secret_key:
        raise SystemExit(
            "Set MINIO_ROOT_USER and MINIO_ROOT_PASSWORD for MinIO-backed Iceberg."
        )
    bucket_name = bucket or settings.minio_iceberg_bucket
    endpoint = settings.minio_endpoint
    if "://" not in endpoint:
        scheme = "https" if settings.minio_secure else "http"
        endpoint = f"{scheme}://{endpoint}"
    properties = {
        "s3.endpoint": endpoint,
        "s3.access-key-id": settings.minio_access_key,
        "s3.secret-access-key": settings.minio_secret_key,
        "s3.region": "us-east-1",
        "s3.force-virtual-addressing": "false",
        "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
    }
    return SqlCatalog(
        "lakehouse_minio",
        uri=f"sqlite:///{(data / 'iceberg_minio.db').as_posix()}",
        warehouse=f"s3://{bucket_name}/warehouse",
        **properties,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--storage", choices=("local", "minio"), default="local")
    parser.add_argument(
        "--bucket",
        help="Existing MinIO bucket for --storage minio; defaults to MINIO_ICEBERG_BUCKET.",
    )
    parser.add_argument("--evolve-schema", action="store_true")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--append-test-row", action="store_true")
    args = parser.parse_args()
    if args.bucket and args.storage != "minio":
        parser.error("--bucket can only be used with --storage minio")
    data = Path(args.data).resolve()
    catalog = create_catalog(data, args.storage, args.bucket)
    namespace = "gold"
    if not catalog.namespace_exists(namespace):
        catalog.create_namespace(namespace)
    source = data / "gold" / "daily_metrics.parquet"
    if not source.exists():
        raise SystemExit("Gold daily_metrics.parquet not found. Run the pipeline first.")
    arrow_table = pq.read_table(source)
    identifier = f"{namespace}.daily_metrics"
    if args.reset and catalog.table_exists(identifier):
        catalog.drop_table(identifier)
    if catalog.table_exists(identifier):
        table = catalog.load_table(identifier)
    else:
        table = catalog.create_table(identifier, arrow_table.schema)
        table.append(arrow_table)
    if args.evolve_schema:
        if "validation_status" not in {field.name for field in table.schema().fields}:
            table.update_schema().add_column(
                "validation_status",
                StringType(),
                "Data-quality status assigned during validation",
            ).commit()
            table = catalog.load_table(identifier)
    if args.append_test_row:
        if "validation_status" not in {field.name for field in table.schema().fields}:
            raise SystemExit("--append-test-row requires --evolve-schema")
        if arrow_table.num_rows == 0:
            raise SystemExit("--append-test-row requires at least one source row")
        row = arrow_table.slice(0, 1).to_pylist()[0]
        row["validation_status"] = "schema-evolution-verification"
        schema = table.schema().as_arrow()
        test_table = pa.Table.from_pylist([row], schema=schema)
        table.append(test_table)
        table.refresh()
    table.refresh()
    verified = table.scan().to_arrow()
    print(f"Iceberg table={identifier} rows={verified.num_rows}")
    print("schema_columns=" + ",".join(field.name for field in table.schema().fields))
    print(f"Snapshot count={len(table.metadata.snapshots)}")
    for snapshot in table.metadata.snapshots[-10:]:
        print(f"snapshot={snapshot.snapshot_id} time={snapshot.timestamp_ms}")
        try:
            snapshot_rows = table.scan(snapshot_id=snapshot.snapshot_id).to_arrow().num_rows
            print(f"snapshot_rows={snapshot_rows}")
        except Exception as exc:
            print(f"snapshot_scan_error={exc}")


if __name__ == "__main__":
    main()
