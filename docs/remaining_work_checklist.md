# Remaining Work Checklist

## Phase 1 — Critical live streaming

- [x] Docker Desktop/Engine and Docker Compose are available and validated.
- [x] Redpanda, application topics and live producer/consumer smoke test pass.
- [x] Malformed/duplicate/DLQ/live restart behavior is covered by integration tests.

## Phase 2 — Lakehouse object storage

- [x] MinIO is healthy with private local credentials.
- [x] Six buckets and isolated object round-trip/checksum were verified.
- [x] Bronze, Silver, Gold and Iceberg warehouse directories were uploaded
  without overwriting existing objects.
- [ ] Decide whether a production catalog is required. Current Iceberg uses a
  local SQL catalog/filesystem warehouse, not MinIO.

## Phase 3 — Analytics engineering and orchestration

- [x] dbt debug, parse, compile, run, test and build verified in an isolated
  temporary DuckDB profile.
- [x] Dagster isolated one-event run returned RUN_SUCCESS.
- [x] Gold tables were published into PostgreSQL using idempotent upserts and
  row counts were verified.

## Phase 4 — Data quality

- [x] Generate stable order IDs for synthetic order events and backfill legacy
  purchase rows when pipeline/Power BI export sees missing IDs.
- [x] Great Expectations validation passed against current Silver/Gold data.
- [x] Exercise Great Expectations negative cases and quarantine behavior with
  isolated invalid datasets.
- [x] Define operational retention and review for Kafka DLQ, quarantine, and
  Iceberg snapshots in `operational_retention.md`.

## Phase 5 — Superset and Power BI

- [x] PostgreSQL/Superset are running and connected to six Gold serving tables.
- [x] Superset SQLLab query, chart and dashboard were verified in the live UI
  runtime.
- [ ] Open Power BI Desktop; import the exported files and apply
  `powerbi/model/star_schema.md`, `powerbi/measures/measures.dax`, and
  `powerbi/queries/load_gold_exports.m`.
- [ ] Capture actual screenshots of the five report pages. Do not create
  synthetic screenshots or claim a PBIX/PBIP exists.

## Phase 6 — Integration verification and portfolio

- [x] Live Kafka, MinIO, and MinIO-backed Iceberg integration checks rerun
  with current services.
- [x] Docker service health and persisted service state verified.
- [x] `.gitignore`, environment template, and public-documentation risks
  reviewed.
- [ ] Optional repository initialization and publication require explicit
  approval. No commit, push, or publication was performed.
