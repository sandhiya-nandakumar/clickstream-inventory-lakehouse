# Testing Guide

Use the project Python 3.11 environment:

```powershell
.\.venv311\Scripts\Activate.ps1
```

## Local checks

```powershell
python -m compileall -q src tests orchestration scripts
python -m pytest -p no:cacheprovider -q
```

Tests that process data use `tmp_path` and do not overwrite project Bronze/Silver/Gold files.

## Live integration checks

Start the required service(s) using [docker_setup.md](./docker_setup.md), then run:

```powershell
$env:KAFKA_BOOTSTRAP_SERVERS = "localhost:19092"
$env:MINIO_ENDPOINT = "localhost:9000"
python -m pytest tests/integration -m integration -q
```

When services or credentials are unavailable, tests skip with an explicit reason. A skipped integration test is not a pass.

## dbt without touching the project database

Use an isolated temporary DuckDB profile for local validation:

```powershell
python -c "import os, subprocess, tempfile, pathlib; root=pathlib.Path.cwd(); temp=tempfile.TemporaryDirectory(prefix='clickstream-dbt-'); profile=pathlib.Path(temp.name)/'profiles.yml'; db=(pathlib.Path(temp.name)/'test.duckdb').as_posix(); profile.write_text('clickstream_lakehouse:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n      path: '+db+'\n      threads: 1\n', encoding='utf-8'); result=subprocess.run([str(root/'.venv311/Scripts/dbt.exe'),'build','--profiles-dir',temp.name,'--target-path',str(pathlib.Path(temp.name)/'target'),'--log-path',str(pathlib.Path(temp.name)/'logs')],cwd=root/'dbt'); temp.cleanup(); raise SystemExit(result.returncode)"
```

This validates the dbt models against the existing Silver Parquet source while keeping the generated dbt database and build artifacts in a temporary directory.

## Isolated pipeline and Dagster

The unit test `tests/test_clean_pipeline.py` runs the CLI against a disposable `tmp_path` dataset. Dagster can also be run from a temporary working directory containing a copied one-event Bronze fixture; do not run the default project job if you need to preserve current generated Gold files.

## Reporting

Record passed, failed, skipped, and blocked tests separately. Do not describe infrastructure-dependent checks as passed when they skipped.
