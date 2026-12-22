# Phase 7 — Live Integration Verification

## Repository and Docker readiness

- Project directory exists, but neither it nor its parent is a Git repository.
- Docker Desktop/Engine and Docker CLI are available from `D:\Docker`.
- Docker client/server versions are 29.10.2.
- Docker Compose v5.8.1 validates `docker-compose.yml` with exit 0.
- Redpanda, Console, MinIO, PostgreSQL and Superset containers are running.

## Live services

| Integration | Result | Evidence |
|---|---|---|
| Redpanda | **VERIFIED** | Healthy broker; cluster health true; Console HTTP 200 |
| Kafka topics / producer / consumer | **VERIFIED** | Application topics created; live test passed; isolated test produced and consumed one event with Bronze count 1 |
| MinIO health / upload / download | **VERIFIED** | API/console HTTP 200; buckets created; 15 Gold objects; isolated SHA-256 round-trip passed |
| Superset health / dashboard queries | **VERIFIED** | Health/login HTTP 200; 6 datasets; SQLLab count 15; live chart/dashboard created |
| PostgreSQL serving connection | **VERIFIED** | Container health; six Gold tables published through container credentials; idempotent script fallback verified |
| Iceberg local SQL catalog | **VERIFIED locally** | 16 rows, 2 snapshots (15/16); isolated append/schema/time-travel test passed |

Live Redpanda, MinIO, PostgreSQL and Superset runtime checks are documented
from actual container and data-operation evidence.

## Safe local evidence

The exact results are in [test_report.md](./test_report.md). The final suite
passed **28/28 tests**. Disposable pipeline, dbt, Dagster, Power BI and Iceberg
checks did not rebuild or reset existing project data.

The Power BI exporter now marks `total_orders` as `NOT_AVAILABLE` when the
source has no usable order IDs. In the current 5,000-event data, the other five
reconciliation metrics matched: event count 5,000; sales 193,563.23; customers
250; products 30; inventory 3,402.

## Remaining manual action

Power BI Desktop report refresh/screenshots and Git initialization/commit
approval remain outside the live Docker runtime verification. The report
datasets, model, measures, page specification, and reconciliation artifacts
are complete; no PBIX/PBIP or Power BI screenshots were found.
