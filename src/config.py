"""Environment-backed configuration for local and optional infrastructure services."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    data_dir: Path = Path(os.getenv("LAKEHOUSE_DATA_DIR", "data"))
    kafka_bootstrap: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    minio_endpoint: str = os.getenv("MINIO_ENDPOINT", "localhost:9000")
    minio_access_key: str = os.getenv("MINIO_ROOT_USER", "")
    minio_secret_key: str = os.getenv("MINIO_ROOT_PASSWORD", "")
    minio_secure: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"
    minio_bronze_bucket: str = os.getenv("MINIO_BRONZE_BUCKET", "lakehouse-bronze")
    minio_silver_bucket: str = os.getenv("MINIO_SILVER_BUCKET", "lakehouse-silver")
    minio_gold_bucket: str = os.getenv("MINIO_GOLD_BUCKET", "lakehouse-gold")
    minio_iceberg_bucket: str = os.getenv("MINIO_ICEBERG_BUCKET", "lakehouse-warehouse")


def get_settings() -> Settings:
    return Settings()
