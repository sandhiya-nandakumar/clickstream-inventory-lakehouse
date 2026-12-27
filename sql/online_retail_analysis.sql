-- Real-data SQL case study: UCI Online Retail (2010-2011).
-- Run after: python scripts/prepare_online_retail.py
-- Execute with: python scripts/run_online_retail_analysis.py
-- This is transaction analysis, separate from the synthetic clickstream demo.

CREATE OR REPLACE VIEW retail_raw AS
SELECT * FROM read_csv_auto('data/online_retail/online_retail_clean.csv', header=true);

-- Clean sales fact. Exclude cancellations, non-positive line values, and
-- unidentified customers so customer/cohort metrics use a consistent grain.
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

CREATE OR REPLACE VIEW customer_dim AS
SELECT
    customer_id,
    ANY_VALUE(country) AS country,
    MIN(invoice_ts) AS first_purchase_ts
FROM sales
GROUP BY customer_id;

CREATE OR REPLACE VIEW product_dim AS
SELECT
    CAST(StockCode AS VARCHAR) AS stock_code,
    ANY_VALUE(Description) AS description
FROM retail_raw
GROUP BY CAST(StockCode AS VARCHAR);

-- Join-based product performance.
CREATE OR REPLACE VIEW top_products AS
SELECT
    p.stock_code,
    p.description,
    COUNT(DISTINCT s.invoice_no) AS orders,
    SUM(s.quantity) AS units,
    ROUND(SUM(s.line_revenue), 2) AS revenue
FROM sales s
JOIN product_dim p USING (stock_code)
GROUP BY p.stock_code, p.description
ORDER BY revenue DESC;

-- Country-level sales and customer performance.
CREATE OR REPLACE VIEW country_performance AS
SELECT
    country,
    COUNT(DISTINCT invoice_no) AS orders,
    COUNT(DISTINCT customer_id) AS customers,
    SUM(quantity) AS units,
    ROUND(SUM(line_revenue), 2) AS revenue
FROM sales
GROUP BY country
ORDER BY revenue DESC;

-- Window function: monthly revenue and month-over-month change.
CREATE OR REPLACE VIEW monthly_revenue AS
WITH monthly AS (
    SELECT invoice_month, SUM(line_revenue) AS revenue
    FROM sales
    GROUP BY invoice_month
), lagged AS (
    SELECT
        invoice_month,
        revenue,
        LAG(revenue) OVER (ORDER BY invoice_month) AS previous_month
    FROM monthly
)
SELECT
    invoice_month,
    ROUND(revenue, 2) AS revenue,
    ROUND(previous_month, 2) AS previous_month,
    ROUND(100.0 * (revenue / NULLIF(previous_month, 0) - 1), 2) AS mom_change_pct
FROM lagged
ORDER BY invoice_month;

-- Cohort retention: cohort is the month of each customer's first purchase.
CREATE OR REPLACE VIEW cohort_retention AS
WITH customer_cohort AS (
    SELECT customer_id, MIN(invoice_month) AS cohort_month
    FROM sales
    GROUP BY customer_id
), activity AS (
    SELECT DISTINCT customer_id, invoice_month
    FROM sales
), cohort_activity AS (
    SELECT
        c.cohort_month,
        a.invoice_month,
        DATE_DIFF('month', c.cohort_month, a.invoice_month) AS month_number,
        COUNT(DISTINCT a.customer_id) AS active_customers
    FROM customer_cohort c
    JOIN activity a USING (customer_id)
    GROUP BY c.cohort_month, a.invoice_month, month_number
), cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM customer_cohort
    GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    a.invoice_month,
    a.month_number,
    s.cohort_customers,
    a.active_customers,
    ROUND(100.0 * a.active_customers / s.cohort_customers, 2) AS retention_pct
FROM cohort_activity a
JOIN cohort_size s USING (cohort_month)
ORDER BY a.cohort_month, a.month_number;
