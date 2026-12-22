from src.pipeline import validate
from src.generate_data import make_events

def test_valid_event_passes():
    row = {
        "event_id":"e1", "event_ts":"2025-01-01T00:00:00Z", "user_id":"u1",
        "session_id":"s1", "event_type":"product_view", "product_id":"p1",
        "quantity":1, "unit_price":10, "stock_after":5
    }
    good, bad = validate([(None, 1, row)])
    assert len(good) == 1 and not bad

def test_invalid_event_is_quarantined():
    row = {"event_id":"e2", "event_type":"unknown"}
    good, bad = validate([(None, 1, row)])
    assert not good and bad


def test_generated_events_with_optional_stock_after_are_valid():
    events = make_events(count=100, seed=42)
    good, bad = validate(
        [(None, line_number, event) for line_number, event in enumerate(events, 1)]
    )
    assert len(good) == len(events)
    assert not bad
