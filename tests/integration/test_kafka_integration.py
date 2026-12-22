import json
import os
import time
import uuid
import base64

import pytest
from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import KafkaError, NoBrokersAvailable
from src.streaming import load_seen_event_ids, process_broker_message

pytestmark = pytest.mark.integration


def test_live_kafka_produce_consume_dlq_and_restart(tmp_path):
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    suffix = uuid.uuid4().hex[:12]
    event_topic = f"lakehouse-it-events-{suffix}"
    dlq_topic = f"lakehouse-it-dlq-{suffix}"
    admin = None
    producer = None
    dlq_producer = None
    consumer = None
    dlq_consumer = None
    try:
        admin = KafkaAdminClient(
            bootstrap_servers=bootstrap,
            client_id=f"lakehouse-it-{suffix}",
            request_timeout_ms=3000,
            api_version_auto_timeout_ms=3000,
        )
    except (NoBrokersAvailable, KafkaError) as exc:
        pytest.skip(f"Kafka/Redpanda is unavailable at {bootstrap}: {exc}")

    try:
        admin.create_topics([
            NewTopic(event_topic, 1, 1),
            NewTopic(dlq_topic, 1, 1),
        ])
        producer = KafkaProducer(bootstrap_servers=bootstrap)
        event = {
            "event_id": f"event-{suffix}",
            "event_type": "product_view",
            "session_id": f"session-{suffix}",
        }
        event_bytes = json.dumps(event).encode("utf-8")
        producer.send(event_topic, value=event_bytes).get(timeout=10)
        producer.send(event_topic, value=event_bytes).get(timeout=10)
        producer.send(event_topic, value=b"{malformed").get(timeout=10)
        producer.flush()

        consumer = KafkaConsumer(
            event_topic,
            bootstrap_servers=bootstrap,
            group_id=f"lakehouse-it-group-{suffix}",
            auto_offset_reset="earliest",
            enable_auto_commit=False,
        )
        dlq_producer = KafkaProducer(
            bootstrap_servers=bootstrap,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            retries=5,
        )
        output = tmp_path / "bronze" / "events.jsonl"
        seen = load_seen_event_ids(output)
        processed = []
        deadline = time.monotonic() + 20
        while len(processed) < 3 and time.monotonic() < deadline:
            for messages in consumer.poll(timeout_ms=1000).values():
                for message in messages:
                    processed.append(
                        process_broker_message(
                            message,
                            output,
                            seen,
                            dlq_producer,
                            dlq_topic,
                            consumer,
                        )
                    )
        assert len(processed) == 3
        assert sum(1 for accepted, _ in processed if accepted) == 1
        bronze_rows = [
            json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()
        ]
        assert len(bronze_rows) == 1
        assert bronze_rows[0]["event_id"] == event["event_id"]
        dlq_producer.flush()
        dlq_producer.close()

        consumer.close()
        consumer = None
        restarted = KafkaConsumer(
            event_topic,
            bootstrap_servers=bootstrap,
            group_id=f"lakehouse-it-group-{suffix}",
            auto_offset_reset="earliest",
            enable_auto_commit=False,
        )
        assert not any(restarted.poll(timeout_ms=3000).values())
        restarted.close()

        dlq_consumer = KafkaConsumer(
            dlq_topic,
            bootstrap_servers=bootstrap,
            group_id=f"lakehouse-it-dlq-group-{suffix}",
            auto_offset_reset="earliest",
            consumer_timeout_ms=15000,
        )
        dead_letters = []
        for messages in dlq_consumer:
            dead_letters.append(json.loads(messages.value))
            if len(dead_letters) == 2:
                break
        reasons = [item["reason"] for item in dead_letters]
        assert "duplicate:event_id" in reasons
        assert any(reason.startswith("malformed_message:") for reason in reasons)
        malformed = next(
            item for item in dead_letters
            if item["reason"].startswith("malformed_message:")
        )
        assert base64.b64decode(malformed["raw_value_base64"]) == b"{malformed"
    finally:
        if consumer is not None:
            consumer.close()
        if dlq_consumer is not None:
            dlq_consumer.close()
        if producer is not None:
            producer.close()
        if dlq_producer is not None:
            dlq_producer.close()
        if admin is not None:
            try:
                admin.delete_topics([event_topic, dlq_topic], timeout_ms=10000)
            finally:
                admin.close()
