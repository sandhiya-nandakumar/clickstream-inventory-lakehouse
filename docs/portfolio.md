# Portfolio Presentation

## Project summary

Built a local-first e-commerce clickstream and inventory lakehouse prototype using Python, Kafka-compatible streaming interfaces, Parquet, DuckDB, PyIceberg, dbt, Dagster, Great Expectations, Streamlit, and Power BI-compatible exports. The batch flow validates event records, writes Silver and Gold datasets, and reconciles Power BI exports against source calculations.

This describes repository implementation only. No paid cloud deployment, production users, business impact, or throughput benchmark is claimed.

## Verified claims

- The existing local dataset contains 5,000 events.
- Pytest passed 28 tests.
- dbt build passed 10/10 nodes and data tests.
- Dagster completed with `RUN_SUCCESS`.
- Live Kafka integration passed on retry after broker-health validation.
- Live MinIO integration and object checksum round-trips passed.
- Iceberg read verification found 17 rows and 3 snapshots.
- Streamlit returned HTTP 200.
- Docker Redpanda, Console, MinIO, PostgreSQL, and Superset services were
  healthy at final validation.
- Power BI export reconciliation passed 6/6 metrics.
- The PBIX opened successfully in Power BI Desktop and loaded an embedded
  data model with five page definitions and 38 visual definitions.

See [integration_verification.md](./integration_verification.md) for the
verified live-service results.

## Screenshots and Power BI report file

The actual PBIX is checked in at
[`../powerbi/Clickstream_Inventory_Lakehouse.pbix`](../powerbi/Clickstream_Inventory_Lakehouse.pbix).
Genuine Desktop screenshots are stored in
[`../powerbi/screenshots/`](../powerbi/screenshots/).

The existing report uses these working five-page names:

- Executive Sales
- Inventory Analytics
- Customer Analytics
- Data Quality & Pipeline Monitoring
- Streaming & Pipeline Health

## Suggested resume entry

**Real-Time Clickstream & Inventory Lakehouse** — Developed a Python medallion pipeline for synthetic commerce events, Parquet, DuckDB analytics, dbt models, Great Expectations validation, Dagster orchestration, local PyIceberg snapshots, and Power BI-compatible exports with reconciliation tests. Added optional Redpanda, MinIO, and Superset integration surfaces; live infrastructure operation remains unverified until Docker-backed tests run.

## Git readiness

This project directory currently has no `.git` metadata, so no working-tree diff or recent commit history can be reviewed. Exact local review/commit commands are provided in the final response; no push is performed.
