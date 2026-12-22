"""Upload local medallion folders without overwriting existing object keys."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import get_settings
from src.storage import upload_directory


def main() -> None:
    settings = get_settings()
    directories = (
        (Path("data/bronze"), settings.minio_bronze_bucket),
        (Path("data/silver"), settings.minio_silver_bucket),
        (Path("data/gold"), settings.minio_gold_bucket),
        (Path("data/warehouse"), settings.minio_iceberg_bucket),
    )
    for local_path, bucket in directories:
        if not local_path.exists():
            print(f"SKIPPED missing local directory: {local_path}")
            continue
        result = upload_directory(local_path, bucket)
        if result["status"] in ("SKIPPED", "EMPTY"):
            print(f"{result['status']}: {local_path}: {result['reason']}")
            continue
        if result["status"] != "COMPLETED":
            raise SystemExit(
                f"Upload blocked for {local_path}: {result.get('reason')}"
            )
        print(
            f"{local_path} -> {bucket}: "
            f"uploaded={len(result['objects'])} "
            f"skipped_existing={len(result['skipped_existing'])}"
        )
        for object_name in result["skipped_existing"]:
            print(f"Skipped existing object: {bucket}/{object_name}")


if __name__ == "__main__":
    main()
