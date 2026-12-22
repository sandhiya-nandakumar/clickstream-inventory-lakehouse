from src.generate_data import make_events


def test_generator_is_reproducible():
    first = make_events(count=100, seed=7, customer_count=10, product_count=5)
    second = make_events(count=100, seed=7, customer_count=10, product_count=5)
    assert first == second


def test_generator_supports_duplicate_injection():
    events = make_events(count=20, seed=3, duplicate_rate=0.1)
    assert len(events) == 22


def test_order_events_have_stable_unique_order_ids():
    first = make_events(count=5000, seed=7)
    second = make_events(count=5000, seed=7)
    order_events = [
        event for event in first
        if event["event_type"] in {"purchase", "order_cancelled", "product_returned"}
    ]
    order_ids = [event["order_id"] for event in order_events]

    assert order_events
    assert all(order_ids)
    assert len(order_ids) == len(set(order_ids))
    assert first == second
