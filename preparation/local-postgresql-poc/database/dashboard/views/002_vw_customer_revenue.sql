
-- Project: Retail Data Platform Modernization
-- Object: dashboard.vw_customer_revenue
-- Purpose: Customer-level revenue and purchasing analysis.
-- Sources: tpch.customer, tpch.orders, tpch.lineitem,
--          tpch.nation, tpch.region
-- Grain: One row per customer.
-- Net revenue excludes tax.

CREATE OR REPLACE VIEW dashboard.vw_customer_revenue AS

SELECT
    c.c_custkey AS customer_key,
    c.c_name AS customer_name,
    n.n_name AS nation_name,
    r.r_name AS region_name,

    COUNT(DISTINCT o.o_orderkey) AS total_orders,

    COUNT(l.l_orderkey) AS total_order_lines,

    ROUND(
        COALESCE(SUM(l.l_extendedprice), 0),
        2
    ) AS gross_extended_sales,

    ROUND(
        COALESCE(
            SUM(l.l_extendedprice * (1 - l.l_discount)),
            0
        ),
        2
    ) AS net_revenue,

    ROUND(
        COALESCE(
            SUM(l.l_extendedprice * (1 - l.l_discount)),
            0
        ) / NULLIF(COUNT(DISTINCT o.o_orderkey), 0),
        2
    ) AS average_order_value,

    MIN(o.o_orderdate) AS first_order_date,

    MAX(o.o_orderdate) AS last_order_date

FROM tpch.customer AS c

INNER JOIN tpch.nation AS n
    ON c.c_nationkey = n.n_nationkey

INNER JOIN tpch.region AS r
    ON n.n_regionkey = r.r_regionkey

LEFT JOIN tpch.orders AS o
    ON c.c_custkey = o.o_custkey

LEFT JOIN tpch.lineitem AS l
    ON o.o_orderkey = l.l_orderkey

GROUP BY
    c.c_custkey,
    c.c_name,
    n.n_name,
    r.r_name;

COMMENT ON VIEW dashboard.vw_customer_revenue IS
    'Customer-level revenue and purchasing metrics derived from TPC-H data. Includes customers without orders.';
