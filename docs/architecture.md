# Architecture

```mermaid
flowchart LR
  G[Synthetic Generator] -->|local batch| B[Bronze JSONL]
  G -. optional live input .-> R[Redpanda]
  R -. live path .-> C[Kafka Consumer]
  C -.-> B
  B --> V[Python Validation / Quarantine]
  V --> S[Silver Parquet]
  S -. expectations; no automatic quarantine link .-> GE[Great Expectations]
  S --> D[DuckDB]
  S --> I[PyIceberg local SQL catalog]
  S --> M[dbt DuckDB models/tests]
  M --> GD[Gold tables]
  D --> GD
  GD --> P[Power BI CSV/Parquet exports]
  GD --> ST[Streamlit]
  GD -. optional publish script .-> PG[PostgreSQL Gold serving]
  PG -. runtime connected .-> SU[Superset]
  B -. optional upload script .-> MIN[MinIO]
  S -. optional upload script .-> MIN
  GD -. optional upload script .-> MIN
  I --> WH[Filesystem Iceberg warehouse]
```

Solid arrows denote the local batch transformation path. Dashed arrows denote
optional integrations; Redpanda, MinIO, PostgreSQL/Superset runtime paths have
not been live-verified in the current environment. The Power BI report itself
was not present for inspection.

## Key design decisions and trade-offs

- Local batch processing remains the default so the core demo works without
  Docker or cloud credentials.
- Parquet is used for portable file-based analytics; DuckDB supplies local
  SQL without a separately managed database server.
- Kafka consumer commits offsets after durable Bronze persistence or a
  confirmed DLQ send. This is at-least-once processing with local ID-based
  replay protection, not distributed exactly-once processing.
- Iceberg currently uses a local SQL catalog and filesystem warehouse. This
  supports local snapshots but is not a shared production catalog or
  MinIO-backed catalog.
- PostgreSQL is the optional serving layer for Superset because a PostgreSQL
  SQLAlchemy connection is available in the compose design; the Superset
  dashboard specification still requires runtime setup and query verification.
- Great Expectations is used for explicit dataframe checks; Python pipeline
  validation remains a separate quarantine path, so a failed expectation does
  not automatically imply a record was quarantined.
- Power BI exports are reproducible files, not a generated PBIX/PBIP report.
  Order-based measures require stable source `order_id` values.
