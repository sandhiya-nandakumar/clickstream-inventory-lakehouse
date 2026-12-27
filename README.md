# Real-Time Clickstream & Inventory Lakehouse

An end-to-end data engineering portfolio project for e-commerce clickstream and inventory analytics. It demonstrates event ingestion, Bronze–Silver–Gold processing, SQL transformations, data-quality validation, orchestration, and Power BI reporting.

<sub>Portfolio demo data is generated and synthetic. It does not represent real customers, transactions, or production traffic.</sub>

## Live demo

**[Open the live Streamlit dashboard](https://clickstream-inventory-lakehouse-qwagtwup6vunvkusjg8vzf.streamlit.app/)**

The dashboard is deployed on Streamlit Community Cloud. The cloud entry point bootstraps a deterministic 5,000-event synthetic dataset when Gold outputs are absent, then runs the existing Streamlit dashboard. No Docker, Kafka broker, MinIO, or Power BI sign-in is required for the hosted demonstration.

## Demonstration finding (synthetic events)

A session-level re-count of the checked-in 5,000-row generated event export found 624 distinct sessions. In the ordered product-view → add-to-cart → purchase funnel:

| Stage | Sessions containing stage |
|---|---:|
| Product view | 568 |
| Add to cart | 510 |
| Purchase | 437 |

The largest adjacent-stage loss was **add-to-cart to purchase: 73 sessions (14.3% of add-to-cart sessions)**. Product-view to add-to-cart lost 58 sessions (10.2%). These are descriptive results from generated demonstration data only—not evidence of actual customer behaviour or a real business problem.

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
          Streamlit + Power BI analytics
```

## Technology stack

- **Streaming:** Redpanda (Kafka-compatible)
- **Storage/table format:** JSONL, Parquet, Apache Iceberg, MinIO integration
- **Processing and SQL:** Python, DuckDB, dbt
- **Orchestration:** Dagster
- **Data quality:** automated Python and dbt checks
- **Analytics:** Streamlit, Power BI, DAX
- **Local services:** Docker Compose; optional PostgreSQL and Superset

## Verified local engineering results

| Validation | Result |
|---|---:|
| Python test suite | **28 passed** |
| Live integration checks | **4 passed** |
| dbt build | **10/10 nodes passed** |
| Dagster batch job | **RUN_SUCCESS** |
| Power BI reconciliation | **6/6 metrics passed** |
| Power BI report | **5 pages, 38 visuals** |
| Existing Iceberg table snapshot history | **3 snapshots** |

The checked-in verification report records 5,000 generated events and 745 reconciled purchase orders after deterministic order-ID backfill. These are local validation results, not production-scale throughput claims. See [docs/test_report.md](docs/test_report.md).

## Power BI report

The validated report is [powerbi/Clickstream_Inventory_Lakehouse.pbix](powerbi/Clickstream_Inventory_Lakehouse.pbix). It contains five pages covering executive sales, inventory, customer/event funnel, data quality, and streaming/pipeline health.

### Dashboard screenshots

**Executive overview**

![Executive overview](powerbi/screenshots/executive_overview.png)

**Sales performance**

![Sales performance](powerbi/screenshots/sales_performance.png)

**Inventory and product analytics**

![Inventory and product analytics](powerbi/screenshots/inventory_product_analytics.png)

## Real-world SQL case study — UCI Online Retail

The synthetic clickstream demo and the real-data case study are deliberately separate. This analysis uses the **UCI Online Retail** transaction dataset (2010–2011) to demonstrate reproducible retail SQL—not real clickstream behaviour.

The workflow downloads and normalizes the public workbook, builds DuckDB views, executes the analytical queries, exports result CSVs locally, and writes a findings report to `docs/online_retail_findings.md`.

```powershell
python -m pip install -r requirements-analysis.txt
python scripts/prepare_online_retail.py
python scripts/run_online_retail_analysis.py
```

The analysis covers:
- Revenue, units, invoices, customers, and date coverage after documented filters.
- Top products and country-level performance using joins and aggregations.
- Monthly revenue and month-over-month change using `LAG`.
- Customer cohort retention by first-purchase month.

**Reproducibility and interpretation:** the SQL excludes cancellation invoices, non-positive quantity/price lines, and rows without a customer ID from the sales view. The report records these definitions and is generated from the downloaded source when the command is run. The raw workbook and generated CSVs are not committed. No numerical findings are claimed until the workflow has been executed; after running it, review and commit the generated `docs/online_retail_findings.md`.

See [SQL analysis](sql/online_retail_analysis.sql), [case-study instructions](docs/real_data_sql_case_study.md), and [findings report](docs/online_retail_findings.md).

## Deploy the Streamlit demo

1. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
2. Choose **New app** and select `sandhiya-nandakumar/clickstream-inventory-lakehouse`, branch `main`.
3. Set **Main file path** to `streamlit_app.py`.
4. In Advanced settings, set the dependency file to `requirements-cloud.txt` if the UI exposes that field; otherwise copy its dependencies into `requirements.txt` for the deployment.
5. Deploy. The public app is available at the **Live demo** link above.

The hosted app uses a generated dataset and ephemeral cloud storage. It is a portfolio demonstration, not a persistent production service.

## Run locally (Windows PowerShell)

Use Python 3.11 for the project's tested environment.

```powershell
py -3.11 -m venv .venv311
.\\.venv311\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.generate_data --count 5000
python -m src.pipeline
streamlit run src/dashboard.py
```

For Docker-backed services and the Redpanda streaming path, follow [docs/docker_setup.md](docs/docker_setup.md) and [docs/testing.md](docs/testing.md). Do not run destructive reset commands against data you want to preserve.

## Repository structure

- `src/` — event generation, producer/consumer, pipeline, dashboard
- `scripts/` — service setup and operational utilities
- `sql/` — real-dataset analytical SQL
- `dbt/` — SQL models and data tests
- `orchestration/` — Dagster definitions
- `tests/` — unit and integration tests
- `data/` — Bronze, Silver, and Gold runtime data (not committed)
- `powerbi/` — PBIX, DAX, model assets, exports, screenshots, validation
- `docs/` — architecture, setup, testing, and verification reports

## Important limitations

- Clickstream and inventory events are synthetic; no real customer data or production traffic is represented.
- The UCI Online Retail analysis is a separate real-world transaction dataset and must not be conflated with the synthetic clickstream demo.
- Iceberg uses the catalog and storage configuration documented in the repository; do not describe it as an S3-backed REST catalog unless separately configured and verified.
- Superset assets/configuration are not a deployed dashboard.
- Reported engineering metrics are tied to checked-in local validation evidence and are not guarantees of live service availability.
