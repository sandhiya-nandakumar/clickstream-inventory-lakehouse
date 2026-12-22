import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_export_and_reconciliation_on_isolated_fixture(tmp_path):
    root = Path(__file__).resolve().parents[1]
    data = tmp_path / "data"
    (data / "silver").mkdir(parents=True)
    (data / "gold").mkdir(parents=True)
    events = pd.DataFrame([
        {
            "event_id": "e1",
            "event_ts": "2026-01-02T10:00:00Z",
            "customer_id": "c1",
            "user_id": "c1",
            "session_id": "s1",
            "event_type": "product_view",
            "product_id": "SKU-001",
            "category_id": "CAT-01",
            "quantity": 1,
            "unit_price": 10.0,
            "order_id": None,
            "source": "test",
        },
        {
            "event_id": "e2",
            "event_ts": "2026-01-02T10:10:00Z",
            "customer_id": "c1",
            "user_id": "c1",
            "session_id": "s1",
            "event_type": "purchase",
            "product_id": "SKU-001",
            "category_id": "CAT-01",
            "quantity": 2,
            "unit_price": 10.0,
            "order_id": "o1",
            "source": "test",
        },
    ])
    events.to_parquet(data / "silver" / "events.parquet", index=False)
    pd.DataFrame([{
        "product_id": "SKU-001",
        "stock_after": 8,
        "event_ts": "2026-01-02T10:10:00Z",
        "low_stock": True,
    }]).to_csv(data / "gold" / "gold_inventory.csv", index=False)
    pd.DataFrame([{"event_date": "2026-01-02", "total_events": 2}]).to_csv(
        data / "gold" / "gold_daily_metrics.csv", index=False
    )
    pd.DataFrame([{"event_type": "purchase", "event_count": 1}]).to_csv(
        data / "gold" / "gold_event_funnel.csv", index=False
    )
    output = tmp_path / "powerbi"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root)
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.powerbi_export",
            "--data",
            str(data),
            "--output",
            str(output),
        ],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    rows = json.loads(
        (output / "validation" / "reconciliation_report.json").read_text(
            encoding="utf-8"
        )
    )
    assert rows and all(row["pass"] for row in rows)
    fact_sales = pd.read_csv(output / "data" / "fact_sales.csv")
    assert fact_sales.loc[0, "sales_amount"] == 20
    assert "date_key" in fact_sales.columns
    assert (output / "data" / "dim_category.csv").exists()


def test_missing_purchase_order_ids_are_backfilled_and_reconciled(tmp_path):
    root = Path(__file__).resolve().parents[1]
    data = tmp_path / "data"
    (data / "silver").mkdir(parents=True)
    (data / "gold").mkdir(parents=True)
    pd.DataFrame([{
        "event_id": "legacy-purchase",
        "event_ts": "2026-01-02T10:00:00Z",
        "customer_id": "customer-1",
        "user_id": "customer-1",
        "session_id": "session-1",
        "event_type": "purchase",
        "product_id": "SKU-001",
        "category_id": "CAT-01",
        "quantity": 1,
        "unit_price": 10.0,
        "order_id": None,
        "source": "legacy-fixture",
    }]).to_parquet(data / "silver" / "events.parquet", index=False)
    pd.DataFrame([{
        "product_id": "SKU-001",
        "stock_after": 3,
        "event_ts": "2026-01-02T10:00:00Z",
        "low_stock": True,
    }]).to_csv(data / "gold" / "gold_inventory.csv", index=False)
    pd.DataFrame([{"event_date": "2026-01-02", "total_events": 1}]).to_csv(
        data / "gold" / "gold_daily_metrics.csv", index=False
    )
    pd.DataFrame([{"event_type": "purchase", "event_count": 1}]).to_csv(
        data / "gold" / "gold_event_funnel.csv", index=False
    )
    output = tmp_path / "powerbi"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root)
    completed = subprocess.run(
        [
            sys.executable, "-m", "src.powerbi_export",
            "--data", str(data), "--output", str(output),
        ],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    rows = json.loads(
        (output / "validation" / "reconciliation_report.json").read_text(
            encoding="utf-8"
        )
    )
    orders = next(row for row in rows if row["metric_name"] == "total_orders")
    assert orders["status"] == "PASS"
    assert orders["source_value"] == 1
    assert orders["exported_value"] == 1
    exported_sales = pd.read_csv(output / "data" / "fact_sales.csv")
    assert exported_sales.loc[0, "order_id"]
