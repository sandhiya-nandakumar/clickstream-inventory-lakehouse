# Real-Time Clickstream & Inventory Lakehouse

An end-to-end, local-first data engineering project for e-commerce clickstream and inventory analytics. It demonstrates event ingestion, Bronze–Silver–Gold data processing, SQL transformations, data-quality validation, orchestration, and Power BI reporting.

## Architecture

```text
Synthetic clickstream / inventory events
        |
        +--> Batch JSONL files
        +--> Kafka producer -> Redpanda -> consumer
                         |
                      Bronze
                         |
             validation + DuckDB SQL
                         |
                 Silver Parquet
                         |
               dbt transformations
                         |
                Gold CSV / Parquet
                         |
          Power BI report + analytics
```

## Technology stack

- **Streaming:** Redpanda (Kafka-compatible)
- **Storage/table format:** JSONL, Parquet, Apache Iceberg, MinIO integration
- **Processing and SQL:** Python, DuckDB, dbt
- **Orchestration:** Dagster
- **Data quality:** automated Python and dbt checks
- **Analytics:** Power BI, DAX, curated CSV/Parquet exports
- **Local services:** Docker Compose; optional PostgreSQL and Superset

## Business questions

- How do event volume, sessions, and sales change over time?
- At which stages do users abandon the shopping funnel?
- Which products have low-stock or inventory risk?
- Do curated Gold metrics reconcile with the source and exported reporting data?

## Verified results

The repository's final verification report records:

| Validation | Result |
|---|---:|
| Python test suite | **28 passed** |
| Live integration checks | **4 passed** |
| dbt build | **10/10 nodes passed** |
| Dagster batch job | **RUN_SUCCESS** |
| Power BI reconciliation | **6/6 metrics passed** |
| Power BI report | **5 pages, 38 visuals** |
| Existing Iceberg table snapshot history | **3 snapshots** |

The current sample dataset contains 5,000 generated events; the Power BI export reconciled 745 purchase orders after deterministic order-ID backfill. These are local validation results, not production-scale throughput claims. See [docs/test_report.md](docs/test_report.md) and [Power BI validation](powerbi/validation/report_validation.md) for details and limitations.

## Power BI report

The validated report file is [powerbi/Clickstream_Inventory_Lakehouse.pbix](powerbi/Clickstream_Inventory_Lakehouse.pbix). It contains five pages covering executive sales, inventory, customer/event funnel, data quality, and streaming/pipeline health.

### Dashboard screenshots

**Executive overview**

![Executive overview](powerbi/screenshots/executive_overview.png)

**Sales performance**

![Sales performance](powerbi/screenshots/sales_performance.png)

**Inventory and product analytics**

![Inventory and product analytics](powerbi/screenshots/inventory_product_analytics.png)

More screenshots are available in [powerbi/screenshots](powerbi/screenshots/).

## Run locally (Windows PowerShell)

Use Python 3.11 for the project's tested environment.

```powershell
# Create and activate a virtual environment
py -3.11 -m venv .venv311
.\.venv311\Scripts\Activate.ps1

# Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# Generate sample events and run the local batch pipeline
python -m src.generate_data --count 5000
python -m src.pipeline

# Launch the Streamlit dashboard
streamlit run src/dashboard.py
```

For Docker-backed services and the Redpanda streaming path, follow [docs/docker_setup.md](docs/docker_setup.md) and the relevant instructions in [docs/testing.md](docs/testing.md). Do not run destructive reset commands against data you want to preserve.

## Repository structure

- `src/` — event generation, producer/consumer, pipeline, dashboard
- `scripts/` — service setup and operational utilities
- `dbt/` — SQL models and data tests
- `orchestration/` — Dagster definitions
- `tests/` — unit and integration tests
- `data/` — Bronze, Silver, and Gold sample/derived data
- `powerbi/` — PBIX, DAX, model assets, exports, screenshots, validation
- `docs/` — architecture, setup, testing, and verification reports

## Important limitations

- The project is a local-first portfolio demonstration using generated/sample data; no production traffic or real customer data is represented.
- Iceberg uses the catalog and storage configuration documented in the repository; it should not be described as an S3-backed REST catalog unless separately configured and verified.
- Superset assets/configuration should not be presented as a deployed dashboard unless the Superset import and query workflow is independently verified.
- Reported metrics are tied to the checked-in validation evidence and local run; they are not a guarantee of live service availability on another machine.

## Documentation

- [Architecture](docs/architecture.md)
- [Setup guide](docs/setup_guide.md)
- [Docker setup](docs/docker_setup.md)
- [Testing guide](docs/testing.md)
- [Final automated test report](docs/test_report.md)
- [Integration verification](docs/integration_verification.md)
- [Power BI validation](powerbi/validation/report_validation.md)
