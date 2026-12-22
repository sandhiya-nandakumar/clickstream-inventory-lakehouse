import json
import base64
from types import SimpleNamespace
from unittest.mock import Mock

from src.streaming import (
    append_bronze_message,
    dead_letter_payload,
    load_seen_event_ids,
    process_broker_message,
    topic_for_event,
)


def test_malformed_message_goes_to_dead_letter(tmp_path):
    output = tmp_path / "bronze.jsonl"
    accepted, reason = append_bronze_message(output, b"{bad", set())
    assert not accepted
    assert reason.startswith("malformed_message:")
    assert not output.exists()


def test_duplicate_event_id_is_rejected(tmp_path):
    output = tmp_path / "bronze.jsonl"
    event = json.dumps({"event_id": "event-1", "event_type": "product_view"})
    seen = set()
    assert append_bronze_message(output, event, seen)[0]
    accepted, reason = append_bronze_message(output, event, seen)
    assert not accepted
    assert reason == "duplicate:event_id"
    assert len(output.read_text(encoding="utf-8").splitlines()) == 1


def test_event_topic_routing():
    assert topic_for_event({"event_type": "inventory_received"}) == "inventory-events"
    assert topic_for_event({"event_type": "purchase"}) == "order-events"
    assert topic_for_event({"event_type": "product_view"}) == "clickstream-events"


def test_existing_bronze_ids_survive_consumer_restart(tmp_path):
    output = tmp_path / "bronze.jsonl"
    event = json.dumps({"event_id": "persisted-1"})
    assert append_bronze_message(output, event, set())[0]
    restored_seen_ids = load_seen_event_ids(output)
    accepted, reason = append_bronze_message(output, event, restored_seen_ids)
    assert not accepted
    assert reason == "duplicate:event_id"
    assert len(output.read_text(encoding="utf-8").splitlines()) == 1


def test_dead_letter_preserves_malformed_payload():
    raw = b"\xff{bad-json"
    result = dead_letter_payload(raw, "invalid_json", "events", 1, 42)
    assert base64.b64decode(result["raw_value_base64"]) == raw


def test_failed_dead_letter_does_not_commit_offset(tmp_path):
    message = SimpleNamespace(
        value=b"{bad",
        topic="clickstream-events",
        partition=0,
        offset=8,
    )
    consumer = Mock()
    producer = Mock()
    producer.send.return_value.get.side_effect = TimeoutError("broker unavailable")
    try:
        process_broker_message(
            message,
            tmp_path / "events.jsonl",
            set(),
            producer,
            "dead-letter-events",
            consumer,
        )
    except TimeoutError:
        pass
    else:
        raise AssertionError("Expected failed DLQ publication to propagate")
    consumer.commit.assert_not_called()


def test_duplicate_is_dead_lettered_before_offset_commit(tmp_path):
    message = SimpleNamespace(
        value=json.dumps({"event_id": "persisted"}).encode("utf-8"),
        topic="clickstream-events",
        partition=0,
        offset=9,
    )
    consumer = Mock()
    producer = Mock()
    output = tmp_path / "events.jsonl"
    output.write_text(json.dumps({"event_id": "persisted"}) + "\n", encoding="utf-8")

    accepted, reason = process_broker_message(
        message, output, {"persisted"}, producer, "dead-letter-events", consumer
    )

    assert not accepted
    assert reason == "duplicate:event_id"
    producer.send.assert_called_once()
    producer.send.return_value.get.assert_called_once_with(timeout=30)
    consumer.commit.assert_called_once()


def test_valid_bronze_write_commits_only_after_persistence(tmp_path):
    message = SimpleNamespace(
        value=json.dumps({"event_id": "persist-1"}).encode("utf-8"),
        topic="clickstream-events",
        partition=1,
        offset=12,
    )
    consumer = Mock()
    producer = Mock()
    output = tmp_path / "bronze" / "events.jsonl"
    accepted, reason = process_broker_message(
        message, output, set(), producer, "dead-letter-events", consumer
    )
    assert accepted and reason is None
    assert output.exists()
    consumer.commit.assert_called_once()
    producer.send.assert_not_called()
