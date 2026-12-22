# Power BI Report Build Specification

Power BI Desktop is available and the actual PBIX has been opened and loaded.
The checked-in report is
`powerbi/Clickstream_Inventory_Lakehouse.pbix`. The report contains five
working pages and the supporting CSV/Parquet exports remain available for
refresh and reconciliation.

## Import

1. Open Power BI Desktop.
2. Import CSV files from `powerbi/data/` for all 8 fact/dimension tables.
3. Confirm `date_key` is numeric and `event_ts` is DateTime.
4. Mark `dim_date` as the date table and use `dim_date[date]` as the date column.
5. Apply the relationships in `powerbi/model/star_schema.md`.
6. Add the measures from `powerbi/measures/measures.dax`.
7. Apply the date, event, inventory, and reconciliation values shown below.

## Five required pages

### 1. Executive Overview
- KPI cards: Total Sales, Total Orders, Total Events, Unique Customers.
- Line chart: Daily Sales; column chart: Monthly Sales.
- Funnel chart or bar chart: Event Funnel.
- Inventory card: Available Inventory.
- Reconciliation banner: 6/6 reconciliation metrics pass.

### 2. Sales Performance
- Line chart: Daily Sales by date.
- Column chart: Monthly Sales.
- Bar chart: Sales by product and category.
- KPI: Average Order Value.
- Table: order, customer, product, quantity, and sales amount.

### 3. Customer and Event Funnel
- Funnel: Product Views, Add-to-Cart Count, Purchase Count.
- KPIs: Purchase Conversion Rate, Add-to-Cart Conversion Rate,
  Cart Abandonment Estimate.
- Slicer: dim_date date range.
- Table: customer event and purchase activity.

### 4. Inventory and Product Analytics
- Bar chart: Event Count by product.
- Bar chart: Sales by product.
- Matrix: product, category, events, inventory, low-stock flag.
- KPIs: Available Inventory, Low-Stock Products, Stockout Products.
- Slicer: category and low-stock flag.

### 5. Data Quality Monitoring
- Cards: total records, valid records, invalid records, pass rate.
- Table: reconciliation metric, source, export, difference, status.
- Inventory and event funnel checks remain available for cross-validation.

## Save and publish

Save as `powerbi/ClickstreamInventoryLakehouse.pbix`.
Keep the source synthetic and remove private credentials from screenshots.
