
-- Project: Retail Data Platform Modernization
-- Object: dashboard.vw_monthly_sales
-- Purpose: Validate reporting view against source data.

-- CHECK 1: Overall source-to-view reconciliation

SELECT
    (SELECT COUNT(DISTINCT o_orderkey)
     FROM tpch.orders) AS source_orders,

    (SELECT SUM(total_orders)
     FROM dashboard.vw_monthly_sales) AS view_orders,

    (SELECT COUNT(*)
     FROM tpch.lineitem) AS source_line_items,

    (SELECT SUM(total_order_lines)
     FROM dashboard.vw_monthly_sales) AS view_line_items;


-- CHECK 2: Monthly reconciliation
-- Expected: zero rows

WITH source_monthly AS (
    SELECT
        DATE_TRUNC('month', o.o_orderdate)::DATE AS month_start,
        COUNT(DISTINCT o.o_orderkey) AS total_orders,
        COUNT(DISTINCT o.o_custkey) AS customers_with_orders,
        COUNT(l.l_orderkey) AS total_order_lines,
        ROUND(SUM(l.l_extendedprice), 2) AS gross_extended_sales,
        ROUND(
            SUM(l.l_extendedprice * (1 - l.l_discount)), 2
        ) AS net_revenue
    FROM tpch.orders o
    INNER JOIN tpch.lineitem l
        ON o.o_orderkey = l.l_orderkey
    GROUP BY 1
),
comparison AS (
    SELECT
        COALESCE(s.month_start, v.month_start) AS month_start,
        s.total_orders AS source_orders,
        v.total_orders AS view_orders,
        s.total_order_lines AS source_lines,
        v.total_order_lines AS view_lines,
        s.net_revenue AS source_revenue,
        v.net_revenue AS view_revenue
    FROM source_monthly s
    FULL OUTER JOIN dashboard.vw_monthly_sales v
        ON s.month_start = v.month_start
)
SELECT *
FROM comparison
WHERE source_orders IS DISTINCT FROM view_orders
   OR source_lines IS DISTINCT FROM view_lines
   OR source_revenue IS DISTINCT FROM view_revenue;


-- CHECK 3: Orders without line items
-- Expected: zero

SELECT
    COUNT(*) AS orders_without_lineitems
FROM tpch.orders o
LEFT JOIN tpch.lineitem l
    ON o.o_orderkey = l.l_orderkey
WHERE l.l_orderkey IS NULL;


-- CHECK 4: Monthly record count

SELECT
    COUNT(*) AS total_months
FROM dashboard.vw_monthly_sales;


-- CHECK 5: Revenue must be non-negative

SELECT *
FROM dashboard.vw_monthly_sales
WHERE net_revenue < 0
   OR gross_extended_sales < 0;
