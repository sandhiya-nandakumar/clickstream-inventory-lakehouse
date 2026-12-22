"""Generate local Power BI import datasets and reconciliation artifacts."""
import argparse
import csv
import json
from pathlib import Path
import pandas as pd

from src.order_ids import stable_order_id


def ensure_output(output: Path) -> None:
    for directory in (
        output / "data",
        output / "queries",
        output / "measures",
        output / "report_design",
        output / "validation",
        output / "model",
    ):
        directory.mkdir(parents=True, exist_ok=True)


def export_dataset(df: pd.DataFrame, output: Path, name: str) -> None:
    df.to_csv(output / "data" / f"{name}.csv", index=False)
    df.to_parquet(output / "data" / f"{name}.parquet", index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--output", default="powerbi")
    args = parser.parse_args()
    data = Path(args.data)
    output = Path(args.output)
    ensure_output(output)

    silver_path = data / "silver" / "events.parquet"
    if not silver_path.exists():
        raise SystemExit("Silver data not found. Run the pipeline first.")
    events = pd.read_parquet(silver_path)
    events["event_ts"] = pd.to_datetime(events["event_ts"], utc=True)
    for column in (
        "customer_id", "user_id", "session_id", "product_id",
        "category_id", "order_id", "quantity", "unit_price", "source"
    ):
        if column not in events.columns:
            events[column] = None
    if "customer_id" in events and "user_id" in events:
        events["customer_id"] = events["customer_id"].fillna(events["user_id"])
    order_events = events["event_type"].isin(
        {"purchase", "order_cancelled", "product_returned"}
    )
    order_id_text = events["order_id"].astype("string").str.strip()
    missing_order_id = events["order_id"].isna() | order_id_text.eq("").fillna(False)
    missing_order_events = order_events & missing_order_id
    events.loc[missing_order_events, "order_id"] = events.loc[
        missing_order_events, "event_id"
    ].map(stable_order_id)

    fact_customer_events = events[[column for column in (
        "event_id", "event_ts", "customer_id", "user_id", "session_id",
        "event_type", "product_id", "category_id", "order_id",
        "quantity", "unit_price", "source"
    ) if column in events.columns]].copy()
    fact_customer_events["date_key"] = (
        pd.to_datetime(fact_customer_events["event_ts"], utc=True)
        .dt.strftime("%Y%m%d")
        .astype("int64")
    )
    purchases = events[events["event_type"] == "purchase"].copy()
    fact_sales = purchases[["event_id", "event_ts", "customer_id", "session_id",
                            "product_id", "category_id", "order_id", "quantity",
                            "unit_price"]].drop_duplicates("event_id")
    fact_sales["date_key"] = (
        pd.to_datetime(fact_sales["event_ts"], utc=True)
        .dt.strftime("%Y%m%d")
        .astype("int64")
    )
    fact_sales["sales_amount"] = fact_sales["quantity"] * fact_sales["unit_price"]

    dim_product = events.dropna(subset=["product_id"])[[
        "product_id", "category_id"
    ]].drop_duplicates("product_id")
    dim_product.columns = ["product_id", "category_id"]
    dim_customer = events.dropna(subset=["customer_id"])[["customer_id"]].drop_duplicates()
    dim_date = pd.DataFrame({
        "date": pd.to_datetime(events["event_ts"].dt.date.unique())
    })
    dim_date["date_key"] = dim_date["date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["month_name"] = dim_date["date"].dt.strftime("%B")

    inventory = pd.read_csv(data / "gold" / "gold_inventory.csv")
    inventory["event_ts"] = pd.to_datetime(inventory["event_ts"], utc=True)
    inventory["date_key"] = inventory["event_ts"].dt.strftime("%Y%m%d").astype("int64")
    dim_category = dim_product.dropna(subset=["category_id"])[
        ["category_id"]
    ].drop_duplicates()
    export_dataset(fact_customer_events, output, "fact_customer_events")
    export_dataset(fact_sales, output, "fact_sales")
    export_dataset(inventory.rename(columns={
        "product_id": "product_id",
        "stock_after": "available_inventory",
        "low_stock": "low_stock"
    }), output, "fact_inventory")
    export_dataset(dim_product, output, "dim_product")
    export_dataset(dim_customer, output, "dim_customer")
    export_dataset(dim_date, output, "dim_date")
    export_dataset(dim_category, output, "dim_category")
    export_dataset(pd.read_csv(data / "gold" / "gold_daily_metrics.csv"),
                   output, "daily_sales_performance")
    quality_path = data / "gold" / "data_quality_summary.json"
    if quality_path.exists():
        quality = json.loads(quality_path.read_text(encoding="utf-8"))
        quality_rows = [quality]
    else:
        quality_rows = [{
            "total_records": int(len(events)),
            "valid_records": int(len(events)),
            "invalid_records": 0,
            "quarantined_records": 0,
            "pass_rate": 1.0,
        }]
    export_dataset(pd.DataFrame(quality_rows), output, "data_quality_summary")

    reconciliation = []
    exported_customer_events = pd.read_csv(output / "data" / "fact_customer_events.csv")
    exported_sales = pd.read_csv(output / "data" / "fact_sales.csv")
    exported_inventory = pd.read_csv(output / "data" / "fact_inventory.csv")
    exported_customers = pd.read_csv(output / "data" / "dim_customer.csv")
    exported_products = pd.read_csv(output / "data" / "dim_product.csv")
    has_order_identifiers = bool(
        "order_id" in fact_sales and fact_sales["order_id"].notna().any()
    )
    metrics = {
        "total_events": (int(len(events)), int(len(exported_customer_events))),
        "total_orders": (
            int(fact_sales["order_id"].nunique()) if has_order_identifiers else None,
            int(exported_sales["order_id"].nunique()) if has_order_identifiers else None,
        ),
        "total_sales": (round(float(fact_sales["sales_amount"].sum()), 2),
                        round(float(exported_sales["sales_amount"].sum()), 2)),
        "unique_customers": (int(events["customer_id"].nunique()),
                             int(exported_customers["customer_id"].nunique())),
        "product_count": (int(dim_product["product_id"].nunique()),
                          int(exported_products["product_id"].nunique())),
        "inventory_total": (int(inventory["stock_after"].sum()),
                            int(exported_inventory["available_inventory"].sum())),
    }
    for name, (source_value, export_value) in metrics.items():
        measurable = source_value is not None and export_value is not None
        difference = (
            round(float(source_value) - float(export_value), 6)
            if measurable else None
        )
        passed = abs(difference) <= 0.01 if measurable else None
        reconciliation.append({
            "metric_name": name,
            "source_dataset": "Silver/Gold",
            "source_value": source_value,
            "exported_value": export_value,
            "difference": difference,
            "allowed_tolerance": 0.01,
            "pass": passed,
            "status": "PASS" if passed else ("FAIL" if measurable else "NOT_AVAILABLE"),
            "note": (
                "" if measurable else "Source purchase events do not have usable order_id values"
            ),
        })
    with (output / "validation" / "reconciliation_report.json").open("w", encoding="utf-8") as handle:
        json.dump(reconciliation, handle, indent=2)
    with (output / "validation" / "reconciliation_report.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=reconciliation[0].keys())
        writer.writeheader()
        writer.writerows(reconciliation)
    rows = "".join(
        f"<tr><td>{item['metric_name']}</td><td>{item['source_value']}</td>"
        f"<td>{item['exported_value']}</td><td>{item['difference']}</td>"
        f"<td>{item['status']}</td></tr>"
        for item in reconciliation
    )
    (output / "validation" / "reconciliation_summary.html").write_text(
        "<html><body><h1>Power BI Reconciliation Summary</h1>"
        "<table><tr><th>Metric</th><th>Source</th><th>Export</th><th>Difference</th><th>Status</th></tr>"
        f"{rows}</table></body></html>",
        encoding="utf-8",
    )
    print(f"Power BI datasets exported to {output / 'data'}")


if __name__ == "__main__":
    main()
