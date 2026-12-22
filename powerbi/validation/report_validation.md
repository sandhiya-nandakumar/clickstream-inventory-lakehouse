# Power BI Report Validation

## Report artifact

- File: `powerbi/Clickstream_Inventory_Lakehouse.pbix`
- Size: 547,757 bytes
- Source checksum: SHA-256 `6E179C5DECF594135D636515C50141437BA4AAA06136D21AB63389FA304E9AAA`
- Backup: `powerbi/backups/`

## Desktop validation

Power BI Desktop successfully opened the report and loaded the embedded
data model. The report is not treated as valid solely because it is a ZIP-like
archive; Desktop opening, model loading, visible visuals, and reconciliation
checks were used as validation evidence.

The PBIX archive contains:

- 5 report page definitions
- 38 visual definitions
- 1 embedded `DataModel` entry

## Page status

| Existing report page | Portfolio equivalent |
|---|---|
| Executive Sales | Executive Overview / sales KPIs |
| Inventory Analytics | Inventory and Product Analytics |
| Customer Analytics | Customer and Event Funnel |
| Data Quality & Pipeline Monitoring | Data Quality Monitoring |
| Streaming & Pipeline Health | Streaming and pipeline health supplement |

The existing five pages cover the intended executive, sales, customer/funnel,
inventory/product, and data-quality areas. Page names were not rewritten inside
the archive because the working PBIX opened successfully and manual archive
mutation could corrupt the report.

## Reconciliation

All six reconciliation rows passed:

- Total events: 5,000
- Total orders: 745
- Total sales: 193,563.23
- Unique customers: 250
- Product count: 30
- Inventory total: 3,402

## Visual evidence

Genuine Power BI Desktop captures are stored in `powerbi/screenshots/`.
