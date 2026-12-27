# Real-data SQL case study — UCI Online Retail

## Dataset

This analysis uses the **UCI Machine Learning Repository — Online Retail** transaction dataset (UK-based online retailer, 2010–2011), not the project's generated clickstream events.

- Dataset page: https://archive.ics.uci.edu/dataset/352/online+retail
- The preparation script downloads the source archive on demand. The workbook and normalized CSV are not committed.
- Run from the repository root:

```powershell
python -m pip install -r requirements-analysis.txt
python scripts/prepare_online_retail.py
python scripts/run_online_retail_analysis.py
```

## What the workflow executes

The DuckDB SQL creates a filtered sales view and analytical views for:
- Top products by net positive line revenue and units.
- Country performance by invoices, customers, units, and revenue.
- Monthly revenue and month-over-month percentage change using `LAG`.
- Cohort retention by first-purchase month and elapsed month number.

## Definitions and caveats

- Invoice numbers beginning with `C` are treated as cancellations and excluded from the sales view.
- Rows with non-positive quantity or unit price are excluded from sales calculations.
- Rows without a customer ID are excluded from customer-level sales and cohort calculations.
- Line revenue is `Quantity * UnitPrice`; it is not a margin or profit measure.
- The dataset is historical transaction data, not clickstream event data and not evidence about the synthetic demo funnel.

## Outputs

The runner writes CSV result tables under `reports/online_retail/` and generates `docs/online_retail_findings.md`. The report includes the run-time row counts, date range, revenue totals, and ranked results computed from the downloaded source.

**Do not copy example values or invent results.** The findings report is generated only when the analysis command successfully executes against the local dataset. Review the generated report before committing it.