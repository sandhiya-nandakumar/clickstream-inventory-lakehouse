"""Publish generated events to a Kafka-compatible Redpanda topic."""
import argparse, json, time
from kafka import KafkaProducer
from src.generate_data import make_events
from src.streaming import topic_for_event
from src.config import get_settings

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--bootstrap", default=get_settings().kafka_bootstrap)
    ap.add_argument("--topic", default=None, help="Override routed topic")
    ap.add_argument("--delay", type=float, default=0.01)
    args = ap.parse_args()
    print(f"Connecting to Redpanda at {args.bootstrap}; topic={args.topic or 'event-type routed'}")
    if args.count < 0:
        ap.error("--count must be non-negative")
    producer = KafkaProducer(
        bootstrap_servers=args.bootstrap,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda v: v.encode("utf-8"),
        retries=5
    )
    published = 0
    failures = []
    try:
        for event in make_events(args.count):
            topic = args.topic or topic_for_event(event)
            future = producer.send(topic, key=event["session_id"], value=event)
            try:
                future.get(timeout=30)
                published += 1
            except Exception as exc:
                failures.append((event.get("event_id"), exc))
                print(f"Failed to publish event {event.get('event_id')}: {exc}")
            if args.delay:
                time.sleep(args.delay)
        producer.flush()
    finally:
        producer.close()
    print(f"Published {published}/{args.count} events")
    if failures:
        raise SystemExit(f"{len(failures)} events failed to publish")
if __name__ == "__main__": main()
