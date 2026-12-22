"""Dagster assets for the existing batch pipeline."""
from pathlib import Path
import subprocess
import sys


def batch_pipeline_asset():
    from dagster import asset

    @asset
    def bronze_source() -> str:
        return str(Path("data/bronze/events.jsonl"))

    @asset(deps=[bronze_source])
    def silver_and_gold() -> dict:
        completed = subprocess.run(
            [sys.executable, "-m", "src.pipeline"],
            check=True,
            capture_output=True,
            text=True,
        )
        return {
            "silver": str(Path("data/silver/events.parquet")),
            "gold": str(Path("data/gold")),
            "stdout": completed.stdout,
        }

    return [bronze_source, silver_and_gold]
