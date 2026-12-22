param(
    [ValidateSet("start", "init", "generate", "consume", "pipeline", "dbt", "dagster", "dashboard", "tests", "powerbi", "iceberg", "stop", "status")]
    [string]$Action = "status"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Python = if (Test-Path ".\.venv311\Scripts\python.exe") {
    ".\.venv311\Scripts\python.exe"
} else {
    "python"
}

switch ($Action) {
    "start" {
        docker compose up -d redpanda console
        docker compose --profile lakehouse up -d minio
    }
    "init" {
        & $Python scripts\init_redpanda_topics.py
        & $Python scripts\init_minio.py
    }
    "generate" {
        & $Python -m src.generate_data --count 5000
    }
    "consume" {
        & $Python -m src.consumer
    }
    "pipeline" {
        & $Python -m src.pipeline
    }
    "dbt" {
        Set-Location "$ProjectRoot\dbt"
        & "$ProjectRoot\.venv311\Scripts\dbt.exe" build --profiles-dir .
        Set-Location $ProjectRoot
    }
    "dagster" {
        & $Python -m dagster job execute -m orchestration.dagster.definitions -j batch_pipeline_job
    }
    "dashboard" {
        & $Python -m streamlit run src/dashboard.py
    }
    "tests" {
        & $Python -m compileall -q src tests orchestration scripts
        & $Python -m pytest -p no:cacheprovider -q
    }
    "powerbi" {
        & $Python -m src.powerbi_export
    }
    "iceberg" {
        & $Python -m src.iceberg_lakehouse
    }
    "stop" {
        docker compose stop redpanda console minio postgres superset
    }
    "status" {
        docker compose ps
    }
}
