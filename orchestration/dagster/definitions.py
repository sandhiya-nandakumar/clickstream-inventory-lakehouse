from dagster import Definitions, ScheduleDefinition, define_asset_job

from orchestration.dagster.assets import batch_pipeline_asset


assets = batch_pipeline_asset()
batch_job = define_asset_job("batch_pipeline_job", selection="*")
schedule = ScheduleDefinition(job=batch_job, cron_schedule="0 * * * *")

defs = Definitions(
    assets=assets,
    jobs=[batch_job],
    schedules=[schedule],
)
