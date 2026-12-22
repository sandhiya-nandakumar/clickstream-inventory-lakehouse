"""Executable Great Expectations validation for the Silver event dataset."""
import json
from pathlib import Path

import great_expectations as gx
import pandas as pd


VALID_EVENT_TYPES = [
    "page_view", "product_search", "product_view", "add_to_cart",
    "remove_from_cart", "checkout_started", "purchase", "order_cancelled",
    "inventory_received", "inventory_adjusted", "inventory_reserved",
    "inventory_replenished", "product_returned", "inventory_update",
]


def serialize_result(value):
    if hasattr(value, "to_json_dict"):
        return value.to_json_dict()
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "dict"):
        return value.dict()
    return str(value)


def validate_silver(
    silver_path: Path,
    gold_metrics_path: Path | None = None,
) -> dict:
    dataframe = pd.read_parquet(silver_path)
    validation_dataframe = dataframe.copy()
    validation_dataframe["event_ts_check"] = validation_dataframe["event_ts"].astype(str)
    required_columns = {
        "event_id", "event_ts", "event_type", "product_id", "quantity",
        "stock_after",
    }
    missing_columns = sorted(required_columns - set(dataframe.columns))
    context = gx.get_context(mode="ephemeral")
    datasource = context.data_sources.add_pandas(name="lakehouse_pandas")
    asset = datasource.add_dataframe_asset(name="silver_events")
    batch_definition = asset.add_batch_definition_whole_dataframe(name="full_silver")
    batch = batch_definition.get_batch(
        batch_parameters={"dataframe": validation_dataframe}
    )
    suite = gx.ExpectationSuite(
        name="silver_event_validation",
        expectations=[
            gx.expectations.ExpectColumnValuesToNotBeNull(column="event_id"),
            gx.expectations.ExpectColumnValuesToBeUnique(column="event_id"),
            gx.expectations.ExpectColumnValuesToNotBeNull(column="event_ts"),
            gx.expectations.ExpectColumnValuesToNotBeNull(column="event_type"),
            gx.expectations.ExpectColumnValuesToBeInSet(
                column="event_type",
                value_set=VALID_EVENT_TYPES,
            ),
            gx.expectations.ExpectColumnValuesToNotBeNull(column="product_id"),
            gx.expectations.ExpectColumnValuesToBeDateutilParseable(
                column="event_ts_check",
            ),
            gx.expectations.ExpectColumnValuesToMatchRegex(
                column="product_id",
                regex=r"^SKU-\d{3,}$",
            ),
            gx.expectations.ExpectColumnValuesToBeBetween(
                column="quantity",
                min_value=0,
                strict_min=False,
                mostly=1.0,
            ),
            gx.expectations.ExpectColumnValuesToBeBetween(
                column="stock_after",
                min_value=0,
                strict_min=False,
                mostly=1.0,
            ),
        ],
    )
    validation = batch.validate(suite)
    serialized = serialize_result(validation)
    if not isinstance(serialized, dict):
        serialized = {"result": serialized}
    gold_count = None
    counts_match = None
    if gold_metrics_path is not None and gold_metrics_path.exists():
        gold_metrics = pd.read_parquet(gold_metrics_path)
        gold_count = int(gold_metrics["total_events"].sum())
        counts_match = gold_count == len(dataframe)
    gx_success = bool(serialized.get("success", False))
    purchase_order_ids_valid = True
    purchase_order_ids_missing = 0
    if "order_id" in dataframe.columns:
        purchase_rows = dataframe["event_type"].eq("purchase")
        purchase_order_ids_missing = int(
            dataframe.loc[purchase_rows, "order_id"].isna().sum()
            + dataframe.loc[purchase_rows, "order_id"].fillna("").astype(str).str.strip().eq("").sum()
        )
        purchase_order_ids_valid = purchase_order_ids_missing == 0
    elif "event_type" in dataframe.columns and dataframe["event_type"].eq("purchase").any():
        purchase_order_ids_valid = False
    overall_success = (
        gx_success
        and not missing_columns
        and counts_match is not False
        and purchase_order_ids_valid
    )
    return {
        "success": overall_success,
        "great_expectations": serialized,
        "checks": {
            "required_columns": {
                "success": not missing_columns,
                "missing": missing_columns,
            },
            "silver_rows": int(len(dataframe)),
            "gold_daily_total_events": gold_count,
            "silver_gold_counts_match": counts_match,
            "purchase_order_ids": {
                "success": purchase_order_ids_valid,
                "missing": purchase_order_ids_missing,
            },
        },
    }


def main() -> None:
    silver_path = Path("data/silver/events.parquet")
    if not silver_path.exists():
        raise SystemExit("Silver data not found. Run the pipeline first.")
    result = validate_silver(
        silver_path,
        Path("data/gold/daily_metrics.parquet"),
    )
    output = Path("data/gold/great_expectations_validation.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Great Expectations validation written to {output}")
    print(f"success={result.get('success') if isinstance(result, dict) else 'unknown'}")


if __name__ == "__main__":
    main()
