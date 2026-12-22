import pandas as pd

from src.gx_validation import validate_silver


def test_great_expectations_accepts_valid_silver(tmp_path):
    silver = tmp_path / "events.parquet"
    pd.DataFrame([{
        "event_id": "e1",
        "event_ts": "2026-01-01T00:00:00Z",
        "event_type": "purchase",
        "product_id": "SKU-001",
        "order_id": "order-e1",
        "quantity": 1,
        "stock_after": 5,
    }]).to_parquet(silver, index=False)
    result = validate_silver(silver)
    assert result["success"] is True


def test_great_expectations_rejects_duplicate_and_negative_quantity(tmp_path):
    silver = tmp_path / "events.parquet"
    pd.DataFrame([
        {
            "event_id": "duplicate",
            "event_ts": "2026-01-01T00:00:00Z",
            "event_type": "unknown",
            "product_id": None,
            "quantity": -1,
        },
        {
            "event_id": "duplicate",
            "event_ts": "bad",
            "event_type": "unknown",
            "product_id": None,
            "quantity": -2,
        },
    ]).to_parquet(silver, index=False)
    result = validate_silver(silver)
    assert result["success"] is False
