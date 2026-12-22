from src.validation import validate_event, write_validation_report


def test_validation_accepts_required_event(tmp_path):
    row = {
        "event_id": "event-1",
        "event_ts": "2026-01-01T00:00:00Z",
        "session_id": "session-1",
        "event_type": "product_view",
        "product_id": "SKU-001",
    }
    assert validate_event(row) == []


def test_validation_writes_summary(tmp_path):
    report = write_validation_report(9, 1, tmp_path / "quality.json")
    assert report["pass_rate"] == 0.9
