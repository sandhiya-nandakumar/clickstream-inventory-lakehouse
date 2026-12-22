"""Streaming helpers that are independently testable without Kafka."""
import json
import base64
import os
from pathlib import Path
from typing import Any


REQUIRED_TOPICS = (
    "clickstream-events",
    "inventory-events",
    "order-events",
    "dead-letter-events",
)
CONSUMER_TOPICS = REQUIRED_TOPICS[:-1]


def topic_for_event(event: dict) -> str:
    event_type = str(event.get("event_type", ""))
    if event_type.startswith("inventory"):
        return "inventory-events"
    if event_type in ("purchase", "order_cancelled", "product_returned"):
        return "order-events"
    return "clickstream-events"


def parse_message(raw: bytes | str) -> dict:
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Kafka value is not a JSON object")
    return parsed


def append_bronze_message(
    output: Path,
    raw: bytes | str,
    seen_event_ids: set[str],
) -> tuple[bool, str | None]:
    try:
        event = parse_message(raw)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        return False, f"malformed_message:{exc}"
    event_id = event.get("event_id")
    if not event_id:
        return False, "missing:event_id"
    if event_id in seen_event_ids:
        return False, "duplicate:event_id"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    seen_event_ids.add(event_id)
    return True, None


def load_seen_event_ids(output: Path) -> set[str]:
    seen = set()
    if not output.exists():
        return seen
    with output.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("event_id"):
                seen.add(str(event["event_id"]))
    return seen


def dead_letter_payload(
    raw: bytes,
    reason: str,
    topic: str,
    partition: int,
    offset: int,
) -> dict[str, Any]:
    return {
        "reason": reason,
        "topic": topic,
        "partition": partition,
        "offset": offset,
        "raw_value_base64": base64.b64encode(raw).decode("ascii"),
    }


def commit_message_offset(consumer, message) -> None:
    from kafka.structs import OffsetAndMetadata, TopicPartition

    partition = TopicPartition(message.topic, message.partition)
    consumer.commit({
        partition: OffsetAndMetadata(message.offset + 1, None, -1)
    })


def process_broker_message(
    message,
    output: Path,
    seen_event_ids: set[str],
    dlq_producer,
    dead_letter_topic: str,
    consumer,
) -> tuple[bool, str | None]:
    accepted, reason = append_bronze_message(
        output,
        message.value,
        seen_event_ids,
    )
    if accepted:
        commit_message_offset(consumer, message)
        return True, None
    dlq_producer.send(
        dead_letter_topic,
        value=dead_letter_payload(
            message.value,
            reason or "unknown_error",
            message.topic,
            message.partition,
            message.offset,
        ),
    ).get(timeout=30)
    commit_message_offset(consumer, message)
    return False, reason
