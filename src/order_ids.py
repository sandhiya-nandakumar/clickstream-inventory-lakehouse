"""Stable synthetic order identifiers derived from source event identities."""
import uuid


def stable_order_id(event_id: object) -> str:
    event_key = str(event_id).strip()
    if not event_key:
        raise ValueError("event_id must not be empty")
    return f"order-{uuid.uuid5(uuid.NAMESPACE_URL, 'clickstream-order:' + event_key).hex}"
