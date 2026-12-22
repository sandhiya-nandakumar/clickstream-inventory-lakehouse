"""Create required Redpanda/Kafka topics when the broker is available."""
import argparse
from kafka.admin import KafkaAdminClient, NewTopic

from src.config import get_settings
from src.streaming import REQUIRED_TOPICS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bootstrap", default=get_settings().kafka_bootstrap)
    args = parser.parse_args()
    admin = KafkaAdminClient(
        bootstrap_servers=args.bootstrap,
        client_id="lakehouse-topic-admin",
    )
    existing = set(admin.list_topics())
    new_topics = [
        NewTopic(name=name, num_partitions=3, replication_factor=1)
        for name in REQUIRED_TOPICS
        if name not in existing
    ]
    if new_topics:
        admin.create_topics(new_topics)
    try:
        verified = set(admin.list_topics())
        missing = set(REQUIRED_TOPICS) - verified
        if missing:
            raise RuntimeError(f"Topic creation did not complete: {sorted(missing)}")
        print("Verified topics:", ", ".join(sorted(set(REQUIRED_TOPICS))))
    finally:
        admin.close()


if __name__ == "__main__":
    main()
