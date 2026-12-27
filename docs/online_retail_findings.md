# UCI Online Retail — findings report

<badge>Not yet executed</badge>

This report is generated from the downloaded UCI Online Retail workbook. No numerical findings are included until the SQL workflow has been run locally.

From the repository root, run:

```powershell
python -m pip install -r requirements-analysis.txt
python scripts/prepare_online_retail.py
python scripts/run_online_retail_analysis.py
```

The runner replaces this file with computed dataset counts, revenue summaries, product and country rankings, monthly revenue changes, and cohort-retention results. It also writes detailed CSV outputs under `reports/online_retail/`.

Source: [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail). This is historical transaction data and is separate from the project's synthetic clickstream demonstration.
