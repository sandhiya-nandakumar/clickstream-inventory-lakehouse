# Docker Desktop and Optional Infrastructure

## Current environment check

Docker Desktop 4.103.0, Docker Engine 29.10.2 and Docker Compose v5.8.1 are
verified. Docker Desktop is installed outside the default PATH at
`D:\Docker`; add `D:\Docker\resources\bin` to PATH only if the Docker CLI is
not otherwise available. Redpanda, MinIO, PostgreSQL and Superset have been
started and health-verified in the project Compose stack.

## Start Docker Desktop manually

Install Docker Desktop for Windows only if it is not already installed through your managed software channel. Launch **Docker Desktop** from the Start menu and wait until it reports that the Engine is running. Then open a new PowerShell terminal in the project directory:

```powershell
Get-Command docker
docker version
docker compose version
```

If Docker Desktop is installed but the command is still missing, verify the standard CLI path and add it to the current terminal `PATH` only if that executable exists:

```powershell
$dockerCli = "C:\Program Files\Docker\Docker\resources\bin"
Test-Path "$dockerCli\docker.exe"
$env:Path = "$dockerCli;$env:Path"
Get-Command docker
docker version
```

If `docker version` shows a Client but no Server, Docker Desktop is installed but its daemon is not running. Start Docker Desktop and wait for Engine readiness; do not reinstall Docker solely for this symptom.

## Configure local secrets

Create `.env` only when it does not already exist. Replace every `replace-with-*` value using private local values before invoking Compose:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Never commit `.env`. The file is excluded by `.gitignore`.

Validate Compose before starting anything:

```powershell
docker compose config
```

## Redpanda

```powershell
docker compose up -d redpanda console
docker compose ps
python scripts/init_redpanda_topics.py
```

Start a consumer in a separate terminal, writing only to a new isolated file:

```powershell
python -m src.consumer --output data/bronze/kafka_events_phase7.jsonl
```

Then publish sample events:

```powershell
python -m src.producer --count 10 --delay 0
```

The producer routes generated events to clickstream, order, and inventory topics. The consumer subscribes to those three topics and sends malformed or duplicate events to `dead-letter-events`. Confirm counters and inspect the dedicated Bronze file without running the default pipeline over the existing project data.

## MinIO

The Compose MinIO image is pinned to the downloaded immutable digest
`coollabsio/minio@sha256:69b55a1c1c5dc285ce04db96689f5b2102317fc77a50680a1874ca6efd1c87f9`.

```powershell
docker compose --profile lakehouse up -d minio
Invoke-WebRequest -UseBasicParsing http://localhost:9000/minio/health/ready
python scripts/init_minio.py
python scripts/minio_roundtrip.py
python scripts/upload_lakehouse_to_minio.py
```

The round-trip script uses a unique temporary bucket and temporary download, then removes only those resources it created. Bulk upload refuses to overwrite objects with matching names.

## PostgreSQL and Superset

```powershell
docker compose --profile superset up -d postgres superset
docker compose ps
Invoke-WebRequest -UseBasicParsing http://localhost:8088/health
```

Create the first Superset administrator from the container environment:

```powershell
docker compose exec -T superset /bin/sh -c 'superset fab create-admin --username "$SUPERSET_ADMIN_USERNAME" --firstname Local --lastname Admin --email "$SUPERSET_ADMIN_EMAIL" --password "$SUPERSET_ADMIN_PASSWORD"'
```

Publish current Gold datasets into PostgreSQL using idempotent upserts:

```powershell
python scripts/publish_gold_to_postgres.py
```

In Superset, connect to the configured PostgreSQL database and select `gold_daily_metrics`, `gold_inventory`, `gold_event_funnel`, `gold_hourly_sales`, `gold_daily_sales`, and `gold_product_performance`. The JSON dashboard specification is not a Superset import bundle; create charts and dashboards in the UI and verify queries against these tables.

## Stop optional services

```powershell
docker compose down
```

This leaves named volumes intact. Do not add `-v` unless you intentionally want to permanently delete the service databases/object store.
