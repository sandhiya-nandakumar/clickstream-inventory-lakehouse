# Operational Retention and Review

## Kafka and dead-letter events

- Retain application Bronze JSONL locally until it has been validated and backed
  up according to the deployment environment.
- Review `dead-letter-events` periodically for malformed payloads, duplicate
  event IDs, missing IDs, and replay failures.
- Use the event topic, partition, and offset in each DLQ payload for replay or
  incident triage.
- Do not replay a DLQ message until its payload, schema, and deduplication
  consequence are understood.
- Set a retention period per environment: a conservative starting policy is
  30 days for raw Bronze and 90 days for DLQ records, subject to data policies.
- For distributed consumers, replace the in-memory/JSONL ID scan with a durable
  idempotency store before production scale.

## Bronze quarantine

- `data/bronze/quarantine.jsonl` contains invalid records and record-level errors.
- Review quarantined records after each strict pipeline run.
- Preserve source record information and repair upstream data when possible.
- Remove quarantine records only after root-cause review and backup.
- Suggested review interval: daily for operational use or before each batch run
  for a local demo.

## Iceberg snapshots

- The existing local SQLite catalog is preserved and remains independent from
  existing project data.
- Retain at least the last 7 days or 10 snapshots for local rollback and demo
  time-travel, whichever is larger.
- Production retention must account for active reads and compaction:
  30-day snapshot minimum, 90-day audit retention where required, and no
  snapshot expiration until all consumers have migrated.
- Run snapshot expiration and file compaction only after backup and after
  confirming no reader still depends on older snapshot IDs.
- When using MinIO as the warehouse, verify credential, bucket, and
  path-style-access behavior before making it the only catalog data source.
