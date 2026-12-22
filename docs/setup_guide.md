# Windows PowerShell Setup Guide

## Supported local environment

Python 3.11 is the verified environment for this implementation.

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Replace the placeholder values in `.env` only if using optional services. Do
not overwrite an existing local `.env`; keep credentials private.

## Batch pipeline

The generator and pipeline write under the project `data` directory. Back up
or isolate existing generated data before running these commands.

```powershell
python -m src.generate_data --count 5000
python -m src.pipeline
python -m src.powerbi_export
python -m src.gx_validation
python -m src.iceberg_lakehouse
python -m pytest -p no:cacheprovider -q
```

## Optional Redpanda

```powershell
docker compose up -d redpanda console
python scripts/init_redpanda_topics.py
python -m src.consumer --topic ecommerce-events
python -m src.producer --count 1000
python -m src.pipeline
```

Docker and live Redpanda are now verified in the current environment. If Docker
is unavailable on another machine, the producer and consumer remain preserved
but this workflow is blocked by that environment.

## Optional MinIO

```powershell
docker compose --profile lakehouse up -d minio
python scripts/init_minio.py
python scripts/minio_roundtrip.py
```

## Optional Superset

```powershell
docker compose --profile superset up -d postgres superset
```

Configure Superset with a PostgreSQL URI only after the Gold tables are loaded into PostgreSQL. The included JSON files are specifications, not verified Superset dashboard artifacts.
