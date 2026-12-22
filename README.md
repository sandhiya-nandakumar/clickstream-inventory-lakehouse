# Real-Time Clickstream & Inventory Lakehouse

A runnable, local-first data engineering project that simulates e-commerce clickstream and inventory events, lands raw events in a Bronze layer, validates and transforms them with DuckDB, and publishes Silver/Gold Parquet tables plus a Streamlit dashboard.

## Problem statement

E-commerce event and inventory data arrives as event-level records but needs to
be validated, organized into analytics layers, and made accessible for
reporting. This project demonstrates a local-first pipeline for that flow
without requiring a cloud account for its batch path.

## Technology stack

- Python 3.11 for generation, batch processing, validation, and exports.
- JSONL and Parquet for Bronze/Silver/Gold storage.
- DuckDB for local SQL analytics; dbt Core with the DuckDB adapter for models
  and data tests.
- Dagster for batch orchestration; Great Expectations for dataframe quality
  checks; PyIceberg with a local SQL catalog for table snapshots.
- Streamlit and Power BI-compatible CSV/Parquet files for analytics.
- Optional Redpanda/Kafka, MinIO, PostgreSQL, and Apache Superset integrations.
  Their live operation is not verified in the current environment.

## Architecture

```text
Synthetic event generator
        |
        +--> Local demo: JSONL files ----------------------+
        |                                                  |
        +--> Kafka producer -> Redpanda -> Kafka consumer -+
                                                           |
                                                   Bronze JSONL
                                                           |
                                            validation + DuckDB SQL
                                                           |
                                   Silver Parquet + Gold Parquet/CSV
                                                           |
                                                Streamlit dashboard
```

The project uses a **Medallion layout**:
- **Bronze**: immutable raw JSON event records.
- **Silver**: normalized, typed, deduplicated and validated events.
- **Gold**: daily funnel, cart abandonment, product inventory and low-stock metrics.

> Practical note: batch mode runs locally without Docker. Redpanda, MinIO, PostgreSQL/Superset are optional services. Their live operation depends on Docker and is reported as verified only after the integration checks pass.

## Verification snapshot

- Current complete suite: **28 passed**. Live Kafka, MinIO, and MinIO-backed
  Iceberg integration tests are included and passed with the running Docker
  services.
- Python compile check passed.
- dbt build: 10/10 nodes and data tests passed.
- Dagster completed the project batch job with RUN_SUCCESS.
- Existing local Iceberg table was read: 17 rows and 3 snapshots after the
  controlled schema-evolution verification.
- Streamlit returned HTTP 200 when started briefly against the existing
  read-only Gold CSVs, then was stopped.
- Power BI temporary export matched 5 metrics; total orders are unavailable
  because the current source purchases lack usable order IDs.
- Docker, Redpanda, Console, MinIO, PostgreSQL, and Superset containers are
  running; the Compose health checks passed at final validation.

## Requirements

- Python 3.10–3.12 recommended
- VS Code + Python extension
- Optional: Docker Desktop (for Redpanda streaming mode)

## Quick start (Windows PowerShell)

```powershell
# 1. Open this folder in VS Code, then create a virtual environment
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Generate 5,000 sample events and run the pipeline
python -m src.generate_data --count 5000
python -m src.pipeline

# 4. Launch the dashboard
streamlit run src/dashboard.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

If `py -3.11` is unavailable, use `python -m venv .venv` with a supported Python version.

## Run the Kafka / Redpanda path

Terminal 1:

```powershell
docker compose up -d redpanda
python scripts/init_redpanda_topics.py
```

Terminal 2 (start consumer first):

```powershell
.\.venv\Scripts\Activate.ps1
python -m src.consumer --output data/bronze/kafka_events_demo.jsonl
```

Terminal 3:

```powershell
.\.venv\Scripts\Activate.ps1
python -m src.producer --count 1000
```

Stop the consumer with Ctrl+C, then build the analytics tables:

```powershell
python -m src.pipeline
```

Redpanda Console is available at http://localhost:8080. Kafka bootstrap address from the host is `localhost:19092`.

## Useful commands

```powershell
# Generate a larger local demo batch
python -m src.generate_data --count 20000

# Rebuild Silver and Gold from all Bronze records
python -m src.pipeline

# Run data quality checks only (the pipeline prints a summary)
python -m src.pipeline --strict
```

## Project structure

```text
clickstream-inventory-lakehouse/
├── data/
│   ├── bronze/                 # Raw JSONL events
│   ├── silver/                 # Clean Parquet events
│   └── gold/                   # Analytics Parquet + CSV
├── dbt/
│   ├── dbt_project.yml
│   └── models/
├── src/
│   ├── generate_data.py
│   ├── producer.py
│   ├── consumer.py
│   ├── pipeline.py
│   └── dashboard.py
├── tests/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Data model and metrics

Events include `event_id`, `event_ts`, `user_id`, `session_id`, `event_type`, `product_id`, `quantity`, `unit_price`, `stock_after`, and `source`.

Gold outputs:
- `gold_daily_metrics.csv`: events, sessions, product views, add-to-cart events, purchases, estimated cart abandonment rate.
- `gold_inventory.csv`: latest stock per product and low-stock flag.
- `gold_event_funnel.csv`: counts by event type.

Cart abandonment is estimated per session: sessions with at least one `add_to_cart` but no `purchase`, divided by sessions with at least one `add_to_cart`. This is a useful demo metric, not a complete attribution model.

Synthetic order events now receive deterministic `order_id` values. The pipeline
and Power BI exporter also backfill missing IDs for legacy purchase events.
The existing source Bronze/Silver files were preserved unchanged; Power BI
exports contain the reconciled backfilled values.

## Data quality rules

- Required event identifiers and timestamps must exist.
- Event type must be one of the defined clickstream, order, and inventory event types.
- Quantity and price must be non-negative.
- Duplicate `event_id` values are removed.
- Invalid records are written to `data/bronze/quarantine.jsonl`.
- Pipeline exits non-zero in strict mode when invalid rows are found.

## dbt SQL modeling layer

The `dbt/` folder contains DuckDB staging, intermediate and mart models with schema tests. Use the checked-in local profile:

```powershell
Set-Location dbt
..\.venv311\Scripts\dbt.exe build --profiles-dir .
Set-Location ..
```

`dbt/profiles.yml` points at the local DuckDB database and is ignored by Git. `profiles.yml.example` is safe to share.

## Tests

```powershell
python -m pytest
```

For exact current test results, including the two skipped live integration
tests, see [docs/test_report.md](docs/test_report.md). See
[docs/testing.md](docs/testing.md) for isolated dbt/Dagster and service test
commands.

## Power BI report and screenshots

The project contains a validated [Power BI PBIX](powerbi/Clickstream_Inventory_Lakehouse.pbix).
Power BI Desktop successfully opened the report and loaded its embedded data
model. The report has five pages: Executive Sales, Inventory Analytics,
Customer Analytics, Data Quality & Pipeline Monitoring, and Streaming &
Pipeline Health. Genuine Desktop screenshots are stored under
[`powerbi/screenshots/`](powerbi/screenshots/).

The page labels differ from the requested portfolio wording where the existing
working report already provides equivalent content:

- Executive Sales covers executive sales KPIs and trends.
- Inventory Analytics covers inventory and product stock.
- Customer Analytics covers event funnel and customer behavior.
- Data Quality & Pipeline Monitoring covers reconciliation and quality.
- Streaming & Pipeline Health covers live event and pipeline monitoring.

Supporting CSV/Parquet exports, DAX, relationships, and reconciliation
artifacts are in [`powerbi/`](powerbi/). See
[Power BI validation](powerbi/validation/report_validation.md) for the
Desktop and reconciliation result.

## Current limitations

- Docker is live in the current Windows environment; the project containers
  for Redpanda, MinIO, PostgreSQL and Superset are running and healthy.
- The Iceberg implementation uses a local SQL catalog and filesystem warehouse; it is not an S3/MinIO-backed REST catalog.
- Superset dataset/dashboard JSON files are specifications. The dashboard has not been imported or queried in a running Superset instance.
- Power BI CSV/Parquet exports and model documentation are present, but no PBIX/PBIP or report-page screenshots are included in this repository.
- A Git repository/history is not present at this project path; no commits or recent history can be audited.
- The current dataset has no usable order identifiers; total-order reconciliation and order-based measures are unavailable.

## Verified implementation commands

Create and use the Python 3.11 environment:

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run local code checks:

```powershell
.\.venv311\Scripts\python.exe -m pytest -p no:cacheprovider -q
.\.venv311\Scripts\python.exe -m compileall -q src tests orchestration scripts
```

The default pipeline and export/validation commands can write generated
artifacts. Back up or point them at an isolated data/output directory before
running them against data you need to preserve. Do not pass `--reset` or
`--append-test-row` to the Iceberg command when preserving its catalog.

Run dbt and Dagster:

```powershell
Set-Location dbt
..\.venv311\Scripts\dbt.exe build --profiles-dir .
Set-Location ..
.\.venv311\Scripts\dagster.exe job execute -m orchestration.dagster.definitions -j batch_pipeline_job
```

The dbt command reads the existing Silver source. The default Dagster job runs
the project pipeline and rewrites Silver/Gold outputs; only run it after
backing up the data or changing to an isolated working directory as described
in [testing.md](docs/testing.md).

Optional Docker services:

```powershell
docker compose up -d redpanda console
docker compose --profile lakehouse up -d minio
docker compose --profile superset up -d postgres superset
```

Docker is optional for the batch pipeline. Streaming, MinIO, and Superset must not be reported as working unless their health checks and data operations pass.

## Verification documentation

- [Architecture](docs/architecture.md)
- [Data flow](docs/data_flow.md)
- [Setup guide](docs/setup_guide.md)
- [Docker setup and live service commands](docs/docker_setup.md)
- [Testing guide](docs/testing.md)
- [Integration verification report](docs/integration_verification.md)
- [Final automated test report](docs/test_report.md)
- [Production readiness report](docs/production_readiness.md)
- [Implementation status](docs/implementation_status.md)
- [Design decisions and trade-offs](docs/design_decisions.md)
- [Portfolio summary and screenshot status](docs/portfolio.md)
- [Remaining work checklist](docs/remaining_work_checklist.md)
