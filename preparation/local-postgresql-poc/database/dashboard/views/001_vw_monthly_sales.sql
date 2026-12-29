
-- Object: dashboard.vw_monthly_sales
-- Purpose: Monthly sales performance reporting.
-- Source: tpch.orders, tpch.lineitem
-- Grain: One row per order month.
--
-- Net revenue excludes tax:
-- extended price * (1 - discount)

CREATE OR REPLACE VIEW dashboard.vw_monthly_sales AS

SELECT
    DATE_TRUNC('month', o.o_orderdate)::DATE AS month_start,

    COUNT(DISTINCT o.o_orderkey) AS total_orders,

    COUNT(DISTINCT o.o_custkey) AS customers_with_orders,

    COUNT(*) AS total_order_lines,

    ROUND(
        SUM(l.l_extendedprice),
        2
    ) AS gross_extended_sales,

    ROUND(
        SUM(l.l_extendedprice * (1 - l.l_discount)),
        2
    ) AS net_revenue,

    ROUND(
        SUM(l.l_extendedprice * (1 - l.l_discount))
        / NULLIF(COUNT(DISTINCT o.o_orderkey), 0),
        2
    ) AS average_order_value,

    ROUND(
        COUNT(*)::NUMERIC
        / NULLIF(COUNT(DISTINCT o.o_orderkey), 0),
        2
    ) AS average_order_lines

FROM tpch.orders AS o

INNER JOIN tpch.lineitem AS l
    ON o.o_orderkey = l.l_orderkey

GROUP BY
    DATE_TRUNC('month', o.o_orderdate)::DATE;
