
-- Project: Retail Data Platform Modernization
-- Validation: dashboard.vw_shipping_metrics
-- Purpose: Reconcile shipping metrics against TPC-H source data.

-- ============================================================
-- 1. Shipping mode coverage
-- Expected: source and view mode counts should match.
-- ============================================================

SELECT
    (SELECT COUNT(DISTINCT l_shipmode)
     FROM tpch.lineitem) AS source_shipping_modes,

    (SELECT COUNT(*)
     FROM dashboard.vw_shipping_metrics) AS view_shipping_modes;


-- ============================================================
-- 2. Shipping mode uniqueness
-- Expected: total_rows = distinct_shipping_modes.
-- ============================================================

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT ship_mode) AS distinct_shipping_modes
FROM dashboard.vw_shipping_metrics;


-- ============================================================
-- 3. Overall line-item and quantity reconciliation
-- Expected: differences = 0.
-- ============================================================

SELECT
    source.total_lines AS source_order_lines,
    report.total_lines AS view_order_lines,

    source.total_quantity AS source_quantity,
    report.total_quantity AS view_quantity,

    source.total_lines - report.total_lines
        AS order_line_difference,

    source.total_quantity - report.total_quantity
        AS quantity_difference

FROM (
    SELECT
        COUNT(*) AS total_lines,
        SUM(l_quantity) AS total_quantity
    FROM tpch.lineitem
) AS source

CROSS JOIN (
    SELECT
        SUM(total_order_lines) AS total_lines,
        SUM(total_quantity_shipped) AS total_quantity
    FROM dashboard.vw_shipping_metrics
) AS report;


-- ============================================================
-- 4. Late line-item reconciliation
-- Expected: source and view late counts should match.
-- ============================================================

SELECT
    (SELECT COUNT(*)
     FROM tpch.lineitem
     WHERE l_receiptdate > l_commitdate)
        AS source_late_lines,

    (SELECT SUM(late_order_lines)
     FROM dashboard.vw_shipping_metrics)
        AS view_late_lines;


-- ============================================================
-- 5. Returned line-item reconciliation
-- Expected: source and view returned counts should match.
-- ============================================================

SELECT
    (SELECT COUNT(*)
     FROM tpch.lineitem
     WHERE l_returnflag = 'R')
        AS source_returned_lines,

    (SELECT SUM(returned_order_lines)
     FROM dashboard.vw_shipping_metrics)
        AS view_returned_lines;


-- ============================================================
-- 6. Gross sales and net revenue reconciliation
-- Expected: both differences = 0.00.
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
        SUM(l_extendedprice) AS gross_sales,
        SUM(
            l_extendedprice * (1 - l_discount)
        ) AS net_revenue
    FROM tpch.lineitem
) AS source

CROSS JOIN (
    SELECT
        SUM(gross_extended_sales) AS gross_sales,
        SUM(net_revenue) AS net_revenue
    FROM dashboard.vw_shipping_metrics
) AS report;


-- ============================================================
-- 7. Shipping-mode-level reconciliation
-- Expected: no rows returned.
-- ============================================================

WITH source_metrics AS (
    SELECT
        l_shipmode AS ship_mode,
        COUNT(*) AS total_order_lines,
        COUNT(DISTINCT l_orderkey) AS total_orders,

        COUNT(*) FILTER (
            WHERE l_receiptdate > l_commitdate
        ) AS late_order_lines,

        SUM(l_quantity) AS total_quantity_shipped,

        COUNT(*) FILTER (
            WHERE l_returnflag = 'R'
        ) AS returned_order_lines,

        SUM(l_extendedprice) AS gross_extended_sales,

        SUM(
            l_extendedprice * (1 - l_discount)
        ) AS net_revenue,

        ROUND(
            AVG(
                (l_receiptdate - l_shipdate)::NUMERIC
            ),
            2
        ) AS average_ship_to_receipt_days

    FROM tpch.lineitem
    GROUP BY l_shipmode
)
SELECT
    COALESCE(s.ship_mode, v.ship_mode) AS ship_mode,

    s.total_order_lines AS source_order_lines,
    v.total_order_lines AS view_order_lines,

    s.late_order_lines AS source_late_lines,
    v.late_order_lines AS view_late_lines,

    s.total_quantity_shipped AS source_quantity,
    v.total_quantity_shipped AS view_quantity,

    s.returned_order_lines AS source_returned_lines,
    v.returned_order_lines AS view_returned_lines,

    s.gross_extended_sales AS source_gross_sales,
    v.gross_extended_sales AS view_gross_sales,

    s.net_revenue AS source_net_revenue,
    v.net_revenue AS view_net_revenue,

    s.average_ship_to_receipt_days AS source_avg_days,
    v.average_ship_to_receipt_days AS view_avg_days

FROM source_metrics AS s
FULL OUTER JOIN dashboard.vw_shipping_metrics AS v
    ON s.ship_mode = v.ship_mode

WHERE
    s.ship_mode IS NULL
    OR v.ship_mode IS NULL
    OR s.total_order_lines IS DISTINCT FROM v.total_order_lines
    OR s.total_orders IS DISTINCT FROM v.total_orders
    OR s.late_order_lines IS DISTINCT FROM v.late_order_lines
    OR s.total_quantity_shipped IS DISTINCT FROM v.total_quantity_shipped
    OR s.returned_order_lines IS DISTINCT FROM v.returned_order_lines
    OR s.gross_extended_sales IS DISTINCT FROM v.gross_extended_sales
    OR s.net_revenue IS DISTINCT FROM v.net_revenue
    OR s.average_ship_to_receipt_days
        IS DISTINCT FROM v.average_ship_to_receipt_days;


-- ============================================================
-- 8. Shipping performance report
-- Manual inspection.
-- ============================================================

SELECT
    ship_mode,
    total_order_lines,
    total_orders,
    late_order_lines,
    late_line_item_percentage,
    average_ship_to_receipt_days,
    returned_order_lines,
    returned_line_item_percentage,
    gross_extended_sales,
    net_revenue
FROM dashboard.vw_shipping_metrics
ORDER BY total_order_lines DESC;
