"""Consume Redpanda events and append raw messages to Bronze JSONL."""
import argparse, json, logging
from pathlib import Path
from kafka import KafkaConsumer, KafkaProducer
from src.config import get_settings
from src.streaming import (
    CONSUMER_TOPICS,
    load_seen_event_ids,
    parse_message,
    process_broker_message,
)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bootstrap", default=get_settings().kafka_bootstrap)
    ap.add_argument("--topic", action="append", default=None)
    ap.add_argument("--group", default="lakehouse-bronze-writer")
    ap.add_argument("--output", default="data/bronze/kafka_events.jsonl")
    ap.add_argument("--dead-letter-topic", default="dead-letter-events")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    topics = args.topic or list(CONSUMER_TOPICS)
    consumer = KafkaConsumer(
        bootstrap_servers=args.bootstrap,
        group_id=args.group,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        value_deserializer=lambda b: b,
        request_timeout_ms=30000,
        session_timeout_ms=10000,
    )
    consumer.subscribe(topics)
    dlq = KafkaProducer(
        bootstrap_servers=args.bootstrap,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        retries=5,
    )
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Listening on {', '.join(topics)}; Ctrl+C to stop.")
    seen_event_ids = load_seen_event_ids(out)
    counters = {"received": 0, "persisted": 0, "dead_lettered": 0}
    try:
        for message in consumer:
            counters["received"] += 1
            try:
                accepted, reason = process_broker_message(
                    message,
                    out,
                    seen_event_ids,
                    dlq,
                    args.dead_letter_topic,
                    consumer,
                )
            except Exception:
                logging.exception(
                    "Message processing failed; offset remains uncommitted"
                )
                raise
            if not accepted:
                counters["dead_lettered"] += 1
                logging.error(
                    "Rejected message offset=%s topic=%s reason=%s",
                    message.offset, message.topic, reason
                )
            else:
                counters["persisted"] += 1
                logging.info(
                    "Bronze persisted event_id=%s topic=%s partition=%s offset=%s",
                    parse_message(message.value).get("event_id"),
                    message.topic,
                    message.partition,
                    message.offset,
                )
    except KeyboardInterrupt:
        print("Consumer stopped.")
    finally:
        logging.info("Consumer counters: %s", counters)
        consumer.close()
        dlq.close()
if __name__ == "__main__": main()
