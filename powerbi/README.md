# Power BI Local Integration

The completed report is stored at:

- `powerbi/Clickstream_Inventory_Lakehouse.pbix`

The PBIX was copied from the validated Power BI Desktop report, opens in
Power BI Desktop, loads the embedded data model, and contains five report
pages:

1. Executive Sales
2. Inventory Analytics
3. Customer Analytics
4. Data Quality & Pipeline Monitoring
5. Streaming & Pipeline Health

The report content covers the requested executive, sales, customer/funnel,
inventory/product, and pipeline-quality areas. The supplied CSV/Parquet exports, DAX, star-schema documentation, and
reconciliation report remain the source-control-ready supporting artifacts.

## Desktop validation

Power BI Desktop opened the PBIX and loaded the embedded `DataModel`. The
report archive contains five page definitions and 38 visual definitions.
The Desktop screenshots confirm the loaded report and visible reconciled
values. The archive should not be replaced by manually rewritten ZIP metadata;
the verified report file is preserved and backed up under `powerbi/backups/`.

Generate import datasets from an existing pipeline run:

```powershell
.\.venv311\Scripts\Activate.ps1
python -m src.powerbi_export
```

The command writes CSV and Parquet exports under `powerbi/data/` and writes reconciliation reports under `powerbi/validation/`.

Power BI Desktop is not included or automated. Import the CSV exports, create the documented relationships, and apply the documented DAX measures. A `.pbip` or `.pbix` is not claimed unless it is actually generated and validated.
