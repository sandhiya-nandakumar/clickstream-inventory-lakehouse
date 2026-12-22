# Portfolio Presentation

## Project summary

Built a local-first e-commerce clickstream and inventory lakehouse prototype using Python, Kafka-compatible streaming interfaces, Parquet, DuckDB, PyIceberg, dbt, Dagster, Great Expectations, Streamlit, and Power BI-compatible exports. The batch flow validates event records, writes Silver and Gold datasets, and reconciles Power BI exports against source calculations.

This describes repository implementation only. No paid cloud deployment, production users, business impact, or throughput benchmark is claimed.

## Verified claims

- The existing local dataset contains 5,000 events; the default pipeline was not rerun in the final verification because it overwrites generated outputs.
- An isolated dbt build completed 4 models and 6 data tests (10 successful nodes).
- Dagster completed an isolated one-event run with temporary output paths.
- Great Expectations previously validated the current Silver dataset with 10 expectations.
- A read-only PyIceberg scan found 16 rows across two snapshots (snapshot scans: 15 and 16 rows).
- Streamlit returned HTTP 200 when started briefly against existing Gold CSVs; the read-only server was stopped after verification.
- Power BI export to a temporary directory reconciled five metrics; `total_orders` was correctly marked unavailable because source purchase records do not have usable order IDs.
- The local and live Python suite completed with 28 passed.
- Docker services for Redpanda, MinIO, PostgreSQL and Superset are healthy.
- Superset has a live Gold database/dataset connection, chart and dashboard.

See [integration_verification.md](./integration_verification.md) for the
verified live-service results. Power BI Desktop and Git commit history remain
manual external deliverables.

## Screenshots and Power BI report file

No `.pbix`, `.pbip`, or report-page screenshots were found in the project. Power BI Desktop was not found at its standard executable path during this audit. No mock or fabricated screenshots are included.

When the report is available, capture the actual five pages using Power BI Desktop or Windows Snipping Tool and save them in `powerbi/screenshots/` using these names:

- `executive-overview.png`
- `customer-behaviour.png`
- `sales-performance.png`
- `product-performance.png`
- `inventory-monitoring.png`

Confirm all visible values use the synthetic project data before publishing screenshots. Do not include private customer or credential data.

## Suggested resume entry

**Real-Time Clickstream & Inventory Lakehouse** — Developed a Python medallion pipeline for synthetic commerce events, Parquet, DuckDB analytics, dbt models, Great Expectations validation, Dagster orchestration, local PyIceberg snapshots, and Power BI-compatible exports with reconciliation tests. Added optional Redpanda, MinIO, and Superset integration surfaces; live infrastructure operation remains unverified until Docker-backed tests run.

## Git readiness

This project directory currently has no `.git` metadata, so no working-tree diff or recent commit history can be reviewed. Exact local review/commit commands are provided in the final response; no push is performed.
