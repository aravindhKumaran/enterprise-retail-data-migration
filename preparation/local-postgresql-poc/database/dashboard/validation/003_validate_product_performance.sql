
-- Project: Retail Data Platform Modernization
-- Validation: dashboard.vw_product_performance
-- Purpose: Validate product-level reporting metrics against TPC-H source data.

-- ============================================================
-- 1. Product coverage
-- Expected: 2,000 source products and 2,000 view rows.
-- ============================================================

SELECT
    (SELECT COUNT(*)
     FROM tpch.part) AS source_products,

    (SELECT COUNT(*)
     FROM dashboard.vw_product_performance) AS view_products;


-- ============================================================
-- 2. Product key uniqueness
-- Expected: total_rows = distinct_products = 2,000.
-- ============================================================

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT product_key) AS distinct_products
FROM dashboard.vw_product_performance;


-- ============================================================
-- 3. Overall sales reconciliation
-- Expected:
-- Gross sales: 2,294,244,174.82
-- Net revenue: 2,045,134,942.09
-- ============================================================

SELECT
    source.gross_sales AS source_gross_sales,
    report.gross_sales AS view_gross_sales,
    source.net_revenue AS source_net_revenue,
    report.net_revenue AS view_net_revenue,

    ROUND(
        source.gross_sales - report.gross_sales,
        2
    ) AS gross_sales_difference,

    ROUND(
        source.net_revenue - report.net_revenue,
        2
    ) AS net_revenue_difference

FROM (
    SELECT
        ROUND(SUM(l_extendedprice), 2) AS gross_sales,
        ROUND(
            SUM(l_extendedprice * (1 - l_discount)),
            2
        ) AS net_revenue
    FROM tpch.lineitem
) AS source

CROSS JOIN (
    SELECT
        ROUND(SUM(gross_extended_sales), 2) AS gross_sales,
        ROUND(SUM(net_revenue), 2) AS net_revenue
    FROM dashboard.vw_product_performance
) AS report;


-- ============================================================
-- 4. Quantity and order-line reconciliation
-- Expected: both differences = 0.
-- ============================================================

SELECT
    source.total_quantity AS source_quantity,
    report.total_quantity AS view_quantity,

    source.total_lines AS source_order_lines,
    report.total_lines AS view_order_lines,

    source.total_quantity - report.total_quantity
        AS quantity_difference,

    source.total_lines - report.total_lines
        AS order_line_difference

FROM (
    SELECT
        SUM(l_quantity) AS total_quantity,
        COUNT(*) AS total_lines
    FROM tpch.lineitem
) AS source

CROSS JOIN (
    SELECT
        SUM(total_quantity_sold) AS total_quantity,
        SUM(total_order_lines) AS total_lines
    FROM dashboard.vw_product_performance
) AS report;


-- ============================================================
-- 5. Supplier relationship reconciliation
-- Expected: both values = 8,000.
-- ============================================================

SELECT
    (SELECT COUNT(*)
     FROM tpch.partsupp) AS source_supplier_relationships,

    (SELECT SUM(supplier_count)
     FROM dashboard.vw_product_performance) AS view_supplier_relationships;


-- ============================================================
-- 6. Product-level sales reconciliation
-- Expected: no rows returned.
-- Identifies products whose sales differ from source data.
-- ============================================================

WITH source_sales AS (
    SELECT
        l_partkey AS product_key,
        SUM(l_quantity) AS total_quantity_sold,
        COUNT(*) AS total_order_lines,
        ROUND(SUM(l_extendedprice), 2) AS gross_extended_sales,
        ROUND(
            SUM(l_extendedprice * (1 - l_discount)),
            2
        ) AS net_revenue
    FROM tpch.lineitem
    GROUP BY l_partkey
)
SELECT
    v.product_key,
    v.total_quantity_sold AS view_quantity,
    s.total_quantity_sold AS source_quantity,
    v.total_order_lines AS view_order_lines,
    s.total_order_lines AS source_order_lines,
    v.gross_extended_sales AS view_gross_sales,
    s.gross_extended_sales AS source_gross_sales,
    v.net_revenue AS view_net_revenue,
    s.net_revenue AS source_net_revenue
FROM dashboard.vw_product_performance AS v
INNER JOIN source_sales AS s
    ON v.product_key = s.product_key
WHERE
    v.total_quantity_sold <> s.total_quantity_sold
    OR v.total_order_lines <> s.total_order_lines
    OR v.gross_extended_sales <> s.gross_extended_sales
    OR v.net_revenue <> s.net_revenue;


-- ============================================================
-- 7. Products without sales
-- Expected: count may be zero or greater.
-- These products must still appear in the view with zero metrics.
-- ============================================================

SELECT
    COUNT(*) AS products_without_sales
FROM dashboard.vw_product_performance
WHERE total_order_lines = 0
  AND total_quantity_sold = 0
  AND net_revenue = 0;


-- ============================================================
-- 8. Supplier coverage per product
-- Expected: no rows returned.
-- Every TPC-H product should have four suppliers in this dataset.
-- ============================================================

SELECT
    p.p_partkey AS product_key,
    COUNT(ps.ps_suppkey) AS source_supplier_count,
    v.supplier_count AS view_supplier_count
FROM tpch.part AS p
LEFT JOIN tpch.partsupp AS ps
    ON p.p_partkey = ps.ps_partkey
INNER JOIN dashboard.vw_product_performance AS v
    ON p.p_partkey = v.product_key
GROUP BY
    p.p_partkey,
    v.supplier_count
HAVING COUNT(ps.ps_suppkey) <> v.supplier_count;


-- ============================================================
-- 9. Top 10 products by net revenue
-- Manual inspection of report output.
-- ============================================================

SELECT
    product_key,
    product_name,
    product_type,
    total_quantity_sold,
    total_orders,
    customers_purchased,
    gross_extended_sales,
    net_revenue,
    average_selling_price,
    supplier_count
FROM dashboard.vw_product_performance
ORDER BY net_revenue DESC
LIMIT 10;
