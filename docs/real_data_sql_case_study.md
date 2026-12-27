# Real-data SQL case study — UCI Online Retail

## Dataset

This analysis uses the **UCI Machine Learning Repository — Online Retail** transaction dataset (UK-based online retailer, 2010–2011), not the project's generated clickstream events. Source: https://archive.ics.uci.edu/dataset/352/online+retail . Download and normalize it with:

```powershell
pip install -r requirements-analysis.txt
python scripts/prepare_online_retail.py
```

## SQL techniques demonstrated

- **Joins:** transaction fact joined to customer and product dimensions derived from the source.
- **Window functions:** `LAG` calculates month-over-month revenue change.
- **Cohort retention:** first-purchase month is the cohort; monthly active customers are compared with cohort size.
- **Data cleaning:** cancellation invoices and non-positive quantity/price lines are excluded from the sales view.

Run the statements in [online_retail_analysis.sql](../sql/online_retail_analysis.sql) from the repository root with DuckDB. The downloaded workbook is intentionally not committed; the script fetches it from UCI on demand.

## Findings status

The SQL is prepared, but query outputs have **not yet been executed and measured in this environment**. Do not quote revenue, retention, top products, or month-over-month percentages until you run the queries and record the output. This avoids inventing findings.
