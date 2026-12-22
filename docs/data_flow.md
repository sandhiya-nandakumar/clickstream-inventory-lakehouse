# Data Flow and Failure Boundaries

```mermaid
flowchart TD
  G[Generator / External Producer] -. optional live input; not verified .-> R[Redpanda]
  R -. live path .-> C[Kafka Consumer]
  C -. fsync before offset commit .-> B[Bronze JSONL]
  C -. invalid/duplicate raw bytes + reason .-> Q[Dead-letter topic]
  B --> V[Python validation]
  V -->|valid + deduplicated| S[Silver Parquet]
  V -->|invalid JSONL records| QF[Quarantine JSONL]
  S --> D[DuckDB persistent tables]
  S --> I[PyIceberg local catalog/warehouse]
  S --> T[dbt models/tests]
  D --> A[Gold Parquet / CSV]
  T --> A
  A --> X[Power BI exports + reconciliation]
  A --> ST[Streamlit]
  A --> PG[Optional PostgreSQL serving tables]
  PG --> SU[Optional Superset]
  B -. optional upload script .-> M[MinIO object storage]
```

In the consumer, offsets are committed only after an event is synchronously appended to Bronze or its dead-letter record is acknowledged by Kafka. A restart reloads event IDs from the Bronze JSONL file. The resulting delivery behavior is at least once with local file deduplication, not a distributed exactly-once transaction.

The MinIO filesystem copy and PostgreSQL Gold export are optional side paths. They are not automatically materialized by the default local batch pipeline. The Redpanda-to-Bronze path is implemented in source but has not been verified against a live broker in this environment.
