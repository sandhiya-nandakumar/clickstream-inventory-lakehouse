# Design Decisions and Trade-offs

## Local-first batch path

The generator and batch pipeline run locally with Python, Parquet, DuckDB, and
filesystem storage. This avoids requiring a broker, cloud account, or managed
database for the basic demonstration. The default pipeline writes generated
Silver/Gold files and DuckDB tables in place, so preserve or isolate those
outputs before rerunning it.

## Streaming delivery and idempotency

The Kafka consumer disables automatic offset commits and commits only after a
Bronze append is flushed to disk or after a dead-letter record is acknowledged.
It reloads event IDs from the local Bronze JSONL file on restart. This provides
at-least-once delivery with local duplicate detection; it does not provide
distributed exactly-once processing, multi-consumer file safety, or a scalable
idempotency index.

## Analytics and table formats

- Parquet gives portable columnar files for the local data layers.
- DuckDB enables local SQL and persistent analytical tables without a separate
  database service.
- dbt adds SQL modeling and tests. Its isolated build was verified against
  existing Silver Parquet with a temporary DuckDB database.
- PyIceberg currently uses a local SQL catalog and filesystem warehouse. It
  is not a shared REST catalog and is not backed by MinIO in the present
  implementation.

## Data quality

Great Expectations runs explicit expectations against Silver data and can
compare Silver/Gold counts. Pipeline validation and quarantine are implemented
separately in Python. A Great Expectations failure is not automatically
connected to record-level quarantine.

## BI and serving

Power BI-compatible CSV/Parquet exports and schema/measure documentation are
provided; the project does not contain a generated PBIX/PBIP file. Power BI
order measures require non-null stable `order_id` values, which are missing in
the current dataset. Superset is configured to use PostgreSQL as the serving
source, but its runtime, charts, and dashboard queries have not been verified.

## Optional infrastructure

Redpanda, MinIO, PostgreSQL, and Superset are described in Docker Compose as
optional local services with persistent named volumes. They are not required
for batch mode. Live Docker health and the application integration suite have
been verified in the current environment.
