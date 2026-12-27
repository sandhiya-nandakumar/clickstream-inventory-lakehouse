-- Real-data SQL case study: UCI Online Retail (2010-2011).
-- Run after: python scripts/prepare_online_retail.py
-- Execute with DuckDB from repository root, e.g. duckdb < sql/online_retail_analysis.sql

CREATE OR REPLACE VIEW retail_raw AS
SELECT * FROM read_csv_auto('data/online_retail/online_retail_clean.csv', header=true);

-- Clean sales fact; exclude cancellations/returns and non-positive line values.
CREATE OR REPLACE VIEW sales AS
SELECT
  CAST(InvoiceNo AS VARCHAR) AS invoice_no,
  CAST(StockCode AS VARCHAR) AS stock_code,
  CAST(CustomerID AS VARCHAR) AS customer_id,
  CAST(Country AS VARCHAR) AS country,
  CAST(InvoiceDate AS TIMESTAMP) AS invoice_ts,
  DATE_TRUNC('month', CAST(InvoiceDate AS TIMESTAMP))::DATE AS invoice_month,
  CAST(Quantity AS INTEGER) AS quantity,
  CAST(UnitPrice AS DOUBLE) AS unit_price,
  CAST(Quantity AS INTEGER) * CAST(UnitPrice AS DOUBLE) AS line_revenue
FROM retail_raw
WHERE NOT STARTS_WITH(CAST(InvoiceNo AS VARCHAR), 'C')
  AND TRY_CAST(Quantity AS INTEGER) > 0
  AND TRY_CAST(UnitPrice AS DOUBLE) > 0
  AND CustomerID IS NOT NULL;

-- JOIN example: build customer and product dimensions from the real transaction file.
CREATE OR REPLACE VIEW customer_dim AS
SELECT customer_id, ANY_VALUE(country) AS country,
       MIN(invoice_ts) AS first_purchase_ts
FROM sales GROUP BY customer_id;
CREATE OR REPLACE VIEW product_dim AS
SELECT stock_code, ANY_VALUE(Description) AS description
FROM retail_raw GROUP BY stock_code;

SELECT c.country, p.stock_code, p.description,
       COUNT(DISTINCT s.invoice_no) AS orders,
       SUM(s.quantity) AS units,
       ROUND(SUM(s.line_revenue), 2) AS revenue
FROM sales s
JOIN customer_dim c USING (customer_id)
JOIN product_dim p USING (stock_code)
GROUP BY c.country, p.stock_code, p.description
ORDER BY revenue DESC
LIMIT 20;

-- Window function: monthly revenue and month-over-month change.
WITH monthly AS (
  SELECT invoice_month, SUM(line_revenue) AS revenue
  FROM sales GROUP BY invoice_month
)
SELECT invoice_month, ROUND(revenue, 2) AS revenue,
       ROUND(LAG(revenue) OVER (ORDER BY invoice_month), 2) AS previous_month,
       ROUND(100 * (revenue / NULLIF(LAG(revenue) OVER (ORDER BY invoice_month), 0) - 1), 2) AS mom_change_pct
FROM monthly ORDER BY invoice_month;

-- Cohort retention: customers grouped by first purchase month.
WITH customer_cohort AS (
  SELECT customer_id, MIN(invoice_month) AS cohort_month FROM sales GROUP BY customer_id
), activity AS (
  SELECT DISTINCT customer_id, invoice_month FROM sales
), cohort_activity AS (
  SELECT c.cohort_month, a.invoice_month,
         DATE_DIFF('month', c.cohort_month, a.invoice_month) AS month_number,
         COUNT(DISTINCT a.customer_id) AS active_customers
  FROM customer_cohort c JOIN activity a USING (customer_id)
  GROUP BY 1,2,3
), cohort_size AS (
  SELECT cohort_month, COUNT(*) AS cohort_customers FROM customer_cohort GROUP BY 1
)
SELECT a.cohort_month, a.month_number, s.cohort_customers,
       a.active_customers,
       ROUND(100.0 * a.active_customers / s.cohort_customers, 2) AS retention_pct
FROM cohort_activity a JOIN cohort_size s USING (cohort_month)
ORDER BY a.cohort_month, a.month_number;
