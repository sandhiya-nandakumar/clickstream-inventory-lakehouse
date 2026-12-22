# Power BI Star Schema

## Facts

- `fact_customer_events`: grain is one event row.
- `fact_sales`: grain is one purchase event row. Revenue is `quantity * unit_price`.
- `fact_inventory`: grain is one product row at the latest observed inventory state.

## Dimensions

- `dim_product`: one row per product.
- `dim_customer`: one row per customer.
- `dim_date`: one row per calendar date.
- `dim_category`: one row per category identifier.

## Relationships

- `dim_product[product_id]` (1) to facts `[product_id]` (*), single direction.
- `dim_customer[customer_id]` (1) to customer event and sales facts (*), single direction.
- `dim_category[category_id]` (1) to `dim_product[category_id]` (*), single direction.
- `dim_date[date_key]` (1) to `fact_customer_events[date_key]`, `fact_sales[date_key]`, and `fact_inventory[date_key]` (*), single direction.

No many-to-many relationship is required for the exported datasets.
