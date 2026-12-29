
-- Project: Retail Data Platform Modernization
-- Object: dashboard.vw_shipping_metrics
-- Purpose: Shipping performance and logistics analysis.
-- Grain: One row per shipping mode.
--
-- Important:
-- Late delivery is measured at line-item level:
-- receipt date > commit date.
-- This is not an order-level delivery SLA.
--
-- Shipping duration = receipt date - ship date.
-- Net revenue excludes tax.
-- Monetary values retain full precision.

CREATE OR REPLACE VIEW dashboard.vw_shipping_metrics AS

SELECT
    l.l_shipmode AS ship_mode,

    COUNT(*) AS total_order_lines,

    COUNT(DISTINCT l.l_orderkey) AS total_orders,

    COUNT(*) FILTER (
        WHERE l.l_receiptdate > l.l_commitdate
    ) AS late_order_lines,

    ROUND(
        COUNT(*) FILTER (
            WHERE l.l_receiptdate > l.l_commitdate
        )::NUMERIC * 100
        / NULLIF(COUNT(*), 0),
        2
    ) AS late_line_item_percentage,

    ROUND(
        AVG(
            (l.l_receiptdate - l.l_shipdate)::NUMERIC
        ),
        2
    ) AS average_ship_to_receipt_days,

    SUM(l.l_quantity) AS total_quantity_shipped,

    COUNT(*) FILTER (
        WHERE l.l_returnflag = 'R'
    ) AS returned_order_lines,

    ROUND(
        COUNT(*) FILTER (
            WHERE l.l_returnflag = 'R'
        )::NUMERIC * 100
        / NULLIF(COUNT(*), 0),
        2
    ) AS returned_line_item_percentage,

    SUM(l.l_extendedprice) AS gross_extended_sales,

    SUM(
        l.l_extendedprice * (1 - l.l_discount)
    ) AS net_revenue

FROM tpch.lineitem AS l

GROUP BY l.l_shipmode;


COMMENT ON VIEW dashboard.vw_shipping_metrics IS
    'Shipping-mode-level logistics metrics. Late delivery is measured at line-item level using receipt date versus commit date, not as an order-level SLA.';
