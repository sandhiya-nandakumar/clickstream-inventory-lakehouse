# Production Readiness Review

## Verified improvements in source

- Kafka consumer uses manual offset commits after Bronze persistence or a successful DLQ publish.
- Consumer reloads existing event IDs from Bronze after restart to prevent repeated writes for already-persisted events.
- Malformed and duplicate message payloads are retained in base64 form in the dead-letter record.
- Producer delivery failures are surfaced with a non-zero exit instead of being reported as success.
- MinIO upload refuses to overwrite an existing object key.
- MinIO round-trip uses a uniquely named bucket and temporary local file.
- Docker Compose declares persistent named volumes, restart policies, and readiness checks for Redpanda, PostgreSQL, MinIO, and Superset.
- Secrets are required through `.env`; a `.env.example` contains placeholders, not actual credentials.
- Power BI/PostgreSQL publishing uses primary-key upserts and does not truncate serving tables.
- Great Expectations validation checks event IDs, event types, timestamps, product IDs, non-negative quantities/inventory, and can compare Silver rows with Gold daily totals.

## Evidence status

The final isolated and live test suite passed **23 tests**. Python compilation,
dbt 10/10, a one-event Dagster run, live Redpanda, live MinIO, PostgreSQL and
Superset runtime checks succeeded.
At-least-once delivery remains the expected Kafka model: a crash after a
Bronze fsync but before offset commit can replay the message; local
persisted-ID detection avoids writing the duplicate a second time and routes
it to the DLQ. See [test_report.md](./test_report.md) for precise evidence and
limitations.

## Remaining production limitations

- The local filesystem Bronze append is not a distributed transactional sink; multiple consumer processes sharing a file are not supported.
- Event-ID deduplication scans the output JSONL on start; a scalable persistent idempotency index is not implemented.
- Redpanda retries and manual offset handling are verified by the live integration suite; production-scale replay and exactly-once behavior remain outside scope.
- MinIO credentials shown by the sample file must be replaced with private values; TLS, policies, and least-privilege users require deployment-specific configuration.
- Iceberg uses a local SQL catalog and filesystem warehouse, not a production REST catalog or MinIO-backed catalog. Snapshot expiration/compaction is not configured.
- The Superset stack is optional and its SQL database/UI/dashboards require runtime initialization and actual query verification.
- No CI workflow, secret scanner, deployment benchmark, alerting stack, or production SLO is claimed.
- The repository has no Git metadata, so diff/history auditing and commit-based release controls are unavailable.
- A secret-pattern scan found no actual credential values in scanned text files; it is not a substitute for a dedicated secret scanner or Git-history scan.
- The current Silver dataset has no usable order IDs, so total-order reconciliation and order-based measures are unavailable until source records carry stable order identifiers.
