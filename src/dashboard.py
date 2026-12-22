"""Streamlit dashboard for the Gold and data-quality layers."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Clickstream & Inventory Lakehouse",
    layout="wide",
)
st.title("Real-Time Clickstream & Inventory Lakehouse")
st.caption("Medallion analytics demo | Bronze -> Silver -> Gold")

gold = Path("data/gold")
daily_file = gold / "gold_daily_metrics.csv"
inv_file = gold / "gold_inventory.csv"
funnel_file = gold / "gold_event_funnel.csv"
sales_file = gold / "gold_daily_sales.csv"
product_file = gold / "gold_product_performance.csv"
quality_file = gold / "data_quality_summary.json"

missing = [str(path) for path in (daily_file, inv_file, funnel_file) if not path.exists()]
if missing:
    st.warning(
        "Gold tables were not found. Run `python -m src.generate_data --count 5000` "
        "and `python -m src.pipeline` first."
    )
    st.stop()

try:
    daily = pd.read_csv(daily_file)
    inv = pd.read_csv(inv_file)
    funnel = pd.read_csv(funnel_file)
except Exception as exc:
    st.error(f"Unable to load Gold datasets: {exc}")
    st.stop()

sales = pd.read_csv(sales_file) if sales_file.exists() else pd.DataFrame(
    columns=["event_date", "total_orders", "total_sales"]
)
products = pd.read_csv(product_file) if product_file.exists() else pd.DataFrame(
    columns=["product_id", "event_count", "unique_customers"]
)
quality = {}
if quality_file.exists():
    quality = json.loads(quality_file.read_text(encoding="utf-8"))

total_events = int(daily["total_events"].sum()) if "total_events" in daily else 0
sessions = int(daily["sessions"].sum()) if "sessions" in daily else 0
purchases = int(daily["purchases"].sum()) if "purchases" in daily else 0
abandon = (
    float(daily["cart_abandonment_rate"].dropna().iloc[-1])
    if "cart_abandonment_rate" in daily and daily["cart_abandonment_rate"].notna().any()
    else 0.0
)
low_stock = int(inv["low_stock"].sum()) if "low_stock" in inv else 0
total_sales = float(sales["total_sales"].sum()) if "total_sales" in sales else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Revenue", f"${total_sales:,.2f}")
c2.metric("Orders", f"{int(sales['total_orders'].sum()) if 'total_orders' in sales else 0:,}")
c3.metric("Events", f"{total_events:,}")
c4.metric("Sessions", f"{sessions:,}")
c5.metric("Cart abandonment", f"{abandon:.1%}")
c6.metric("Low-stock SKUs", low_stock)

overview, sales_tab, funnel_tab, quality_tab = st.tabs(
    ["Overview", "Sales", "Event Funnel", "Data Quality"]
)

with overview:
    left, right = st.columns(2)
    with left:
        st.subheader("Daily event volume")
        if "event_date" in daily and "total_events" in daily:
            st.plotly_chart(
                px.line(daily, x="event_date", y="total_events", markers=True),
                use_container_width=True,
            )
        else:
            st.info("No daily event volume is available.")
    with right:
        st.subheader("Inventory health")
        if not inv.empty:
            st.dataframe(
                inv.sort_values("stock_after"),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No inventory observations are available.")

with sales_tab:
    if not sales.empty:
        sales["event_date"] = pd.to_datetime(sales["event_date"], errors="coerce")
        st.subheader("Daily revenue")
        st.plotly_chart(
            px.line(sales, x="event_date", y="total_sales", markers=True),
            use_container_width=True,
        )
        monthly = sales.dropna(subset=["event_date"]).assign(
            month=lambda frame: frame["event_date"].dt.to_period("M").astype(str)
        ).groupby("month", as_index=False).agg(
            total_sales=("total_sales", "sum"),
            total_orders=("total_orders", "sum"),
        )
        st.subheader("Monthly revenue")
        st.plotly_chart(
            px.bar(monthly, x="month", y="total_sales", text_auto=".2s"),
            use_container_width=True,
        )
    else:
        st.info("No purchase records are available for sales analytics.")

    if not products.empty:
        st.subheader("Product performance")
        st.dataframe(products.sort_values("event_count", ascending=False),
                     use_container_width=True, hide_index=True)
        st.plotly_chart(
            px.bar(products, x="product_id", y="event_count", color="product_id"),
            use_container_width=True,
        )
    else:
        st.info("No product performance records are available.")

with funnel_tab:
    if not funnel.empty:
        st.subheader("Event funnel")
        st.plotly_chart(
            px.bar(funnel, x="event_type", y="event_count", color="event_type"),
            use_container_width=True,
        )
        cart_sessions = int(daily["sessions"].sum()) if "sessions" in daily else 0
        st.caption(
            f"{purchases:,} purchases | {abandon:.1%} session-level cart abandonment"
        )
    else:
        st.info("No event funnel records are available.")

with quality_tab:
    if quality:
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Total records", f"{quality.get('total_records', 0):,}")
        q2.metric("Valid records", f"{quality.get('valid_records', 0):,}")
        q3.metric("Invalid records", f"{quality.get('invalid_records', 0):,}")
        q4.metric("Pass rate", f"{float(quality.get('pass_rate', 0)):.1%}")
        if quality.get("quarantined_records", 0):
            st.warning(
                f"{quality['quarantined_records']} record(s) were quarantined."
            )
        else:
            st.success("No invalid records were quarantined.")
    else:
        st.info("No data-quality summary is available.")

st.download_button(
    "Download Gold daily metrics",
    daily.to_csv(index=False),
    "gold_daily_metrics.csv",
    "text/csv",
)
