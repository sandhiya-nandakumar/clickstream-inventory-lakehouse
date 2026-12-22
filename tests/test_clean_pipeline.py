import os
import subprocess
import sys
import json
from pathlib import Path

import pandas as pd


def test_pipeline_runs_against_isolated_clean_dataset(tmp_path):
    bronze = tmp_path / "data" / "bronze"
    bronze.mkdir(parents=True)
    event = {
        "event_id": "clean-1",
        "event_ts": "2026-01-01T00:00:00Z",
        "user_id": "user-1",
        "session_id": "session-1",
        "event_type": "purchase",
        "product_id": "SKU-001",
        "quantity": 2,
        "unit_price": 25,
        "stock_after": 8,
    }
    (bronze / "events.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")
    project_root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(project_root)
    completed = subprocess.run(
        [sys.executable, "-m", "src.pipeline"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    silver = pd.read_parquet(tmp_path / "data" / "silver" / "events.parquet")
    daily_sales = pd.read_parquet(tmp_path / "data" / "gold" / "daily_sales.parquet")
    assert pd.notna(silver.loc[0, "order_id"])
    assert daily_sales.loc[0, "total_orders"] == 1


def test_pipeline_quarantines_invalid_records_in_strict_mode(tmp_path):
    bronze = tmp_path / "data" / "bronze"
    bronze.mkdir(parents=True)
    valid_purchase = {
        "event_id": "valid-1",
        "event_ts": "2026-01-01T00:00:00Z",
        "user_id": "user-1",
        "session_id": "session-1",
        "event_type": "purchase",
        "product_id": "SKU-001",
        "quantity": 1,
        "unit_price": 10,
    }
    invalid_event = dict(valid_purchase, event_id="invalid-1", event_type="unknown")
    (bronze / "events.jsonl").write_text(
        json.dumps(valid_purchase) + "\n" + json.dumps(invalid_event) + "\n",
        encoding="utf-8",
    )
    project_root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(project_root)
    completed = subprocess.run(
        [sys.executable, "-m", "src.pipeline", "--strict"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    quarantine = [
        json.loads(line)
        for line in (bronze / "quarantine.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(quarantine) == 1
    assert quarantine[0]["record"]["event_id"] == "invalid-1"
    silver = pd.read_parquet(tmp_path / "data" / "silver" / "events.parquet")
    assert silver["event_id"].tolist() == ["valid-1"]
