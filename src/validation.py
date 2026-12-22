"""Reusable validation summary for pipeline and optional Great Expectations integration."""
import json
from pathlib import Path

VALID_TYPES = {
    "page_view", "product_search", "product_view", "add_to_cart",
    "remove_from_cart", "checkout_started", "purchase", "order_cancelled",
    "inventory_received", "inventory_adjusted", "inventory_reserved",
    "inventory_replenished", "product_returned", "inventory_update"
}


def validate_event(row: dict) -> list[str]:
    errors = []
    required = ("event_id", "event_ts", "session_id", "event_type", "product_id")
    for field in required:
        if field not in row or row[field] is None or row[field] == "":
            errors.append(f"missing:{field}")
    if row.get("event_type") not in VALID_TYPES:
        errors.append("invalid_event_type")
    return errors


def write_validation_report(good_count: int, bad_count: int, output: Path) -> dict:
    total = good_count + bad_count
    report = {
        "total_records": total,
        "valid_records": good_count,
        "invalid_records": bad_count,
        "quarantined_records": bad_count,
        "pass_rate": (good_count / total if total else 1.0),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return report
