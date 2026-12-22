"""Publish Gold Parquet tables to PostgreSQL using idempotent upserts."""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import duckdb
import pandas as pd
import psycopg
from dotenv import load_dotenv
import subprocess
import shutil
import json
from psycopg import sql


TABLES = {
    "gold_daily_metrics": ("daily_metrics.parquet", "event_date"),
    "gold_inventory": ("inventory.parquet", "product_id"),
    "gold_event_funnel": ("event_funnel.parquet", "event_type"),
    "gold_hourly_sales": ("hourly_sales.parquet", "hour"),
    "gold_daily_sales": ("daily_sales.parquet", "event_date"),
    "gold_product_performance": ("product_performance.parquet", "product_id"),
}


def postgres_type(column: str, series: pd.Series) -> str:
    if column in ("event_date",):
        return "DATE"
    if column in ("event_ts", "hour"):
        return "TIMESTAMPTZ"
    if pd.api.types.is_bool_dtype(series.dtype):
        return "BOOLEAN"
    if pd.api.types.is_integer_dtype(series.dtype):
        return "BIGINT"
    if pd.api.types.is_float_dtype(series.dtype):
        return "DOUBLE PRECISION"
    return "TEXT"


def to_native(value):
    if value is None or value is pd.NA:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item"):
        return value.item()
    return value


def sql_literal(value):
    if value is None or value is pd.NA:
        return "NULL"
    try:
        if pd.isna(value):
            return "NULL"
    except (TypeError, ValueError):
        pass
    if isinstance(value, pd.Timestamp):
        return "'" + value.to_pydatetime().isoformat(sep=" ").replace("'", "''") + "'"
    if isinstance(value, (bool,)):
        return "TRUE" if bool(value) else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def publish_via_docker(dataframe: pd.DataFrame, table_name: str, primary_key: str) -> int:
    if shutil.which("docker") is None:
        return 1
    columns = list(dataframe.columns)
    definitions = [
        f'"{column}" {postgres_type(column, dataframe[column])}'
        + (" PRIMARY KEY" if column == primary_key else "")
        for column in columns
    ]
    rows = [
        "(" + ",".join(sql_literal(value) for value in row) + ")"
        for row in dataframe.itertuples(index=False, name=None)
    ]
    updates = ",".join(
        f'"{column}"=EXCLUDED."{column}"'
        for column in columns
        if column != primary_key
    )
    statement = (
        f'CREATE TABLE IF NOT EXISTS "{table_name}" (' + ",".join(definitions) + ");\n"
        f'INSERT INTO "{table_name}" (' + ",".join(f'"{column}"' for column in columns)
        + ") VALUES " + ",".join(rows)
        + f' ON CONFLICT ("{primary_key}") DO UPDATE SET {updates};\n'
    )
    result = subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "clickstream-postgres",
            "sh",
            "-c",
            'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"',
        ],
        input=statement,
        text=True,
        capture_output=True,
    )
    if result.returncode:
        print(f"{table_name}: Docker fallback failed")
        return result.returncode
    print(f"{table_name}: upserted {len(rows)} rows from Docker-executed SQL")
    return 0


def main() -> None:
    load_dotenv()
    data = Path(os.getenv("LAKEHOUSE_DATA_DIR", "data"))
    conninfo = {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "dbname": os.environ["POSTGRES_DB"],
        "user": os.environ["POSTGRES_USER"],
        "password": os.environ["POSTGRES_PASSWORD"],
        "connect_timeout": 5,
    }
    try:
        connection = psycopg.connect(**conninfo)
    except psycopg.OperationalError as exc:
        print("Host PostgreSQL connection failed; attempting container-owned credential fallback.")
        fallback_failed = False
        for table_name, (filename, primary_key) in TABLES.items():
            source = data / "gold" / filename
            if not source.exists():
                raise FileNotFoundError(f"Gold source is missing: {source}")
            dataframe = duckdb.query(
                "SELECT * FROM read_parquet(?)",
                params=[str(source)],
            ).df()
            if dataframe.empty:
                print(f"{table_name}: zero rows; no insert performed")
                continue
            if primary_key not in dataframe.columns:
                raise ValueError(f"{table_name} is missing primary key {primary_key}")
            if publish_via_docker(dataframe, table_name, primary_key):
                fallback_failed = True
        if fallback_failed:
            raise SystemExit("Docker fallback was unable to publish one or more Gold tables.")
        return

    with connection:
        with connection.cursor() as cursor:
            for table_name, (filename, primary_key) in TABLES.items():
                source = data / "gold" / filename
                if not source.exists():
                    raise FileNotFoundError(f"Gold source is missing: {source}")
                dataframe = duckdb.query(
                    "SELECT * FROM read_parquet(?)",
                    params=[str(source)],
                ).df()
                if dataframe.empty:
                    print(f"{table_name}: zero rows; no insert performed")
                    continue
                if primary_key not in dataframe.columns:
                    raise ValueError(f"{table_name} is missing primary key {primary_key}")

                definitions = [
                    sql.SQL("{} {}").format(
                        sql.Identifier(column),
                        sql.SQL(postgres_type(column, dataframe[column])),
                    )
                    for column in dataframe.columns
                ]
                definitions.append(sql.SQL("PRIMARY KEY ({})").format(sql.Identifier(primary_key)))
                cursor.execute(
                    sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(
                        sql.Identifier(table_name),
                        sql.SQL(", ").join(definitions),
                    )
                )
                columns = list(dataframe.columns)
                placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in columns)
                updates = [
                    sql.SQL("{} = EXCLUDED.{}").format(
                        sql.Identifier(column), sql.Identifier(column)
                    )
                    for column in columns
                    if column != primary_key
                ]
                statement = sql.SQL(
                    "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO UPDATE SET {}"
                ).format(
                    sql.Identifier(table_name),
                    sql.SQL(", ").join(map(sql.Identifier, columns)),
                    placeholders,
                    sql.Identifier(primary_key),
                    sql.SQL(", ").join(updates),
                )
                rows = [
                    tuple(to_native(value) for value in row)
                    for row in dataframe.itertuples(index=False, name=None)
                ]
                cursor.executemany(statement, rows)
                print(f"{table_name}: upserted {len(rows)} rows from {source}")


if __name__ == "__main__":
    main()
