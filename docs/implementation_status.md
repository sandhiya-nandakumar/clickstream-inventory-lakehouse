# Current Implementation Status

See [test_report.md](./test_report.md) for exact commands and execution
outcomes. Statuses below describe evidence available in this workspace; a
package or Compose entry alone is not treated as proof of a working service.

| Technology / Feature | Status | Evidence | Outstanding |
|---|---|---|---|
| Synthetic generator | COMPLETED AND VERIFIED | Existing dataset contains 5,000 events; local generator and pipeline code exist | Preserve outputs before rerunning |
| Bronze/Silver/Gold batch layers | COMPLETED AND VERIFIED | Existing datasets inspected; pipeline tests use isolated temporary data | Default pipeline overwrites generated outputs |
| Kafka/Redpanda live streaming | COMPLETED AND VERIFIED | Application topics, live producer/consumer, malformed, duplicate and DLQ integration test passed | No remaining broker blocker |
| Retry, DLQ and duplicate handling | COMPLETED AND VERIFIED | Live integration passed with manual offsets, malformed payload, duplicate, DLQ and restart behavior | Distributed exactly-once semantics remain out of scope |
| MinIO storage | COMPLETED AND VERIFIED | 6 buckets, health/console HTTP 200, 2+2+15+20 object counts, SHA-256 round-trip, non-overwriting helper test passed | none for local Docker runtime |
| DuckDB and SQL analytics | COMPLETED AND VERIFIED | Local datasets exist; isolated dbt build passed 10/10 nodes/tests | No claim of production scale |
| PyIceberg | COMPLETED AND VERIFIED | Local catalog read: 17 rows, 3 snapshots; live isolated MinIO-backed catalog test passed | Production REST catalog remains an optional deployment choice |
| dbt Core | COMPLETED AND VERIFIED | Temporary profile/database build: 4 models, 6 tests, PASS=10 | No live service integration needed |
| Dagster | COMPLETED AND VERIFIED | Disposable one-event job returned RUN_SUCCESS and created temporary outputs | Default project job writes into project data directory |
| Great Expectations | IMPLEMENTED BUT NOT VERIFIED | Prior validation recorded 10 expectations successful on current Silver/Gold counts | Runtime validation not rerun this pass |
| Streamlit | COMPLETED AND VERIFIED | Read-only dashboard returned HTTP 200; service was stopped after check | Start locally for a live demo |
| Power BI exports | COMPLETED AND VERIFIED | Refreshed export: 6 reconciliations pass; stable IDs backfilled for export | Legacy source Bronze/Silver was preserved and not overwritten |
| Power BI report file/screenshots | MANUAL BLOCKER | Export/model/measure/page specifications are complete; no PBIX/PBIP or Desktop executable is available | Open Power BI Desktop manually, build/save/report, and capture authentic screenshots |
| Superset | COMPLETED AND VERIFIED | PostgreSQL/Postgres metadata DB, admin login, 6 Gold datasets, SQLLab query, chart and dashboard created | Continue visual design only if desired |
| Docker Compose services | COMPLETED AND VERIFIED | Docker client/server running; Compose config/Redpanda/MinIO/PostgreSQL/Superset containers healthy | Persisted volumes continue to hold service state |
| Git portfolio readiness | BLOCKED | `.gitignore` and project documentation inspected | No Git metadata, screenshots, or Power BI report file |

The current pytest suite result is **28 passed**. Live Kafka, MinIO, and
MinIO-backed Iceberg integration tests are included and passing.
