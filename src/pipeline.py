"""Validate Bronze events and build Silver/Gold Parquet tables with DuckDB."""
import argparse, json
from pathlib import Path
import duckdb
import pandas as pd
from src.order_ids import stable_order_id
from src.validation import write_validation_report
from src.config import get_settings

BRONZE = Path("data/bronze")
SILVER = Path("data/silver")
GOLD = Path("data/gold")
VALID_TYPES = {
    "page_view", "product_search", "product_view", "add_to_cart",
    "remove_from_cart", "checkout_started", "purchase", "order_cancelled",
    "inventory_received", "inventory_adjusted", "inventory_reserved",
    "inventory_replenished", "product_returned", "inventory_update"
}
REQUIRED = {"event_id", "event_ts", "user_id", "session_id", "event_type", "product_id"}

def read_bronze(bronze_dir: Path | None = None):
    bronze_dir = bronze_dir or BRONZE
    records = []
    for path in sorted(bronze_dir.glob("*.jsonl")):
        if path.name == "quarantine.jsonl": continue
        with path.open(encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                try: records.append((path, line_no, json.loads(line)))
                except json.JSONDecodeError: records.append((path, line_no, {"_parse_error": True}))
    return records

def validate(records):
    good, bad = [], []
    for path, line_no, row in records:
        errors = []
        if "_parse_error" in row: errors.append("invalid_json")
        missing = REQUIRED - set(row)
        if missing: errors.append("missing:" + ",".join(sorted(missing)))
        if row.get("event_type") not in VALID_TYPES: errors.append("invalid_event_type")
        try:
            pd.to_datetime(row.get("event_ts"), utc=True, errors="raise")
        except Exception: errors.append("invalid_timestamp")
        for field in ("quantity", "unit_price", "stock_after"):
            value = row.get(field)
            if value is None or value == "":
                if field == "stock_after":
                    continue
                continue
            try:
                if float(value) < 0: errors.append(f"negative_{field}")
            except (TypeError, ValueError): errors.append(f"invalid_{field}")
        if errors: bad.append({"source_file": str(path), "line": line_no, "errors": errors, "record": row})
        else: good.append(row)
    return good, bad

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument(
        "--data",
        default=str(get_settings().data_dir),
        help="Data root containing bronze, silver, and gold directories.",
    )
    args = ap.parse_args()
    data_root = Path(args.data)
    bronze = data_root / "bronze"
    silver = data_root / "silver"
    gold = data_root / "gold"
    silver.mkdir(parents=True, exist_ok=True); gold.mkdir(parents=True, exist_ok=True); bronze.mkdir(parents=True, exist_ok=True)
    records = read_bronze(bronze)
    if not records:
        message = "No Bronze events found. Run: python -m src.generate_data --count 5000"
        print(message)
        if args.strict:
            raise SystemExit(message)
        return
    good, bad = validate(records)
    quarantine_path = bronze / "quarantine.jsonl"
    if bad:
        with quarantine_path.open("w", encoding="utf-8") as f:
            for item in bad: f.write(json.dumps(item) + "\n")
    elif quarantine_path.exists():
        quarantine_path.unlink()
    if not good:
        print(f"No valid events. Quarantined {len(bad)}."); return
    df = pd.DataFrame(good).drop_duplicates("event_id", keep="last")
    for optional_column in (
        "customer_id", "category_id", "order_id", "device_type",
        "traffic_source", "stock_after"
    ):
        if optional_column not in df:
            df[optional_column] = None
    if "customer_id" in df and "user_id" in df:
        df["customer_id"] = df["customer_id"].fillna(df["user_id"])
    order_events = df["event_type"].isin(
        {"purchase", "order_cancelled", "product_returned"}
    )
    order_id_text = df["order_id"].astype("string").str.strip()
    missing_order_id = df["order_id"].isna() | order_id_text.eq("").fillna(False)
    for index, event_id in df.loc[
        order_events & missing_order_id, "event_id"
    ].items():
        df.at[index, "order_id"] = stable_order_id(event_id)
    df["event_ts"] = pd.to_datetime(df["event_ts"], utc=True)
    for col in ("quantity", "unit_price", "stock_after"): df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df["event_date"] = df["event_ts"].dt.date.astype(str)
    silver_path = silver / "events.parquet"
    df.to_parquet(silver_path, index=False)

    con = duckdb.connect(str(data_root / "lakehouse.duckdb"))
    con.register("df", df)
    con.execute("CREATE OR REPLACE TABLE silver_events AS SELECT * FROM df")
    con.register("events_df", df)
    daily = con.execute("""
      SELECT event_date,
        COUNT(*) AS total_events,
        COUNT(DISTINCT session_id) AS sessions,
        COUNT(*) FILTER (WHERE event_type='product_view') AS product_views,
        COUNT(*) FILTER (WHERE event_type='add_to_cart') AS add_to_cart_events,
        COUNT(*) FILTER (WHERE event_type='purchase') AS purchases
      FROM events_df GROUP BY event_date ORDER BY event_date
    """).df()
    # Session-level abandonment is calculated explicitly to avoid event-level denominator errors.
    session_flags = df.groupby("session_id").agg(
        has_cart=("event_type", lambda x: (x == "add_to_cart").any()),
        has_purchase=("event_type", lambda x: (x == "purchase").any())
    )
    eligible = session_flags[session_flags.has_cart]
    abandonment = float((~eligible.has_purchase).mean()) if len(eligible) else 0.0
    daily["cart_abandonment_rate"] = abandonment

    latest = df.sort_values("event_ts").groupby("product_id", as_index=False).tail(1)[["product_id", "stock_after", "event_ts"]].copy()
    latest["low_stock"] = latest["stock_after"] <= 10
    funnel = df.groupby("event_type", as_index=False).size().rename(columns={"size": "event_count"})
    purchases = df[df["event_type"] == "purchase"].copy()
    purchases["sales_amount"] = purchases["quantity"] * purchases["unit_price"]
    hourly_sales = purchases.assign(hour=purchases["event_ts"].dt.floor("h")).groupby("hour", as_index=False).agg(
        total_orders=("order_id", "nunique"),
        total_sales=("sales_amount", "sum")
    )
    daily_sales = purchases.assign(event_date=purchases["event_ts"].dt.date.astype(str)).groupby("event_date", as_index=False).agg(
        total_orders=("order_id", "nunique"),
        total_sales=("sales_amount", "sum")
    )
    product_performance = df.groupby("product_id", as_index=False).agg(
        event_count=("event_id", "count"),
        unique_customers=("customer_id", "nunique") if "customer_id" in df else ("user_id", "nunique")
    )
    daily.to_parquet(gold / "daily_metrics.parquet", index=False)
    daily.to_csv(gold / "gold_daily_metrics.csv", index=False)
    latest.to_parquet(gold / "inventory.parquet", index=False)
    latest.to_csv(gold / "gold_inventory.csv", index=False)
    funnel.to_parquet(gold / "event_funnel.parquet", index=False)
    funnel.to_csv(gold / "gold_event_funnel.csv", index=False)
    hourly_sales.to_parquet(gold / "hourly_sales.parquet", index=False)
    hourly_sales.to_csv(gold / "gold_hourly_sales.csv", index=False)
    daily_sales.to_parquet(gold / "daily_sales.parquet", index=False)
    daily_sales.to_csv(gold / "gold_daily_sales.csv", index=False)
    product_performance.to_parquet(gold / "product_performance.parquet", index=False)
    product_performance.to_csv(gold / "gold_product_performance.csv", index=False)
    quality_report = write_validation_report(
        len(good),
        len(bad),
        gold / "data_quality_summary.json",
    )
    con.register("daily_df", daily)
    con.register("inventory_df", latest)
    con.register("funnel_df", funnel)
    con.register("hourly_sales_df", hourly_sales)
    con.register("daily_sales_df", daily_sales)
    con.register("product_performance_df", product_performance)
    con.execute("CREATE OR REPLACE TABLE gold_daily_metrics AS SELECT * FROM daily_df")
    con.execute("CREATE OR REPLACE TABLE gold_inventory AS SELECT * FROM inventory_df")
    con.execute("CREATE OR REPLACE TABLE gold_event_funnel AS SELECT * FROM funnel_df")
    con.execute("CREATE OR REPLACE TABLE gold_hourly_sales AS SELECT * FROM hourly_sales_df")
    con.execute("CREATE OR REPLACE TABLE gold_daily_sales AS SELECT * FROM daily_sales_df")
    con.execute("CREATE OR REPLACE TABLE gold_product_performance AS SELECT * FROM product_performance_df")
    con.close()
    print(f"Bronze rows: {len(records)} | valid: {len(good)} | deduplicated: {len(df)} | quarantined: {len(bad)}")
    print(f"Cart abandonment rate: {abandonment:.1%}")
    print(f"Data quality pass rate: {quality_report['pass_rate']:.1%}")
    print(f"Outputs: {silver_path}, {GOLD}")
    if args.strict and bad: raise SystemExit("Strict mode failed: invalid rows were quarantined.")
if __name__ == "__main__": main()
