
-- Project: Retail Data Platform Modernization
-- Object: dashboard.vw_product_performance
-- Purpose: Product-level sales and supplier analysis.
-- Grain: One row per product (p_partkey).
-- Net revenue excludes tax.
--
-- Sales and supplier relationships are aggregated independently
-- to prevent join multiplication.
-- Monetary values retain full precision for accurate aggregation.

CREATE OR REPLACE VIEW dashboard.vw_product_performance AS

WITH product_sales AS (
    SELECT
        l.l_partkey AS product_key,
        SUM(l.l_quantity) AS total_quantity_sold,
        COUNT(*) AS total_order_lines,
        COUNT(DISTINCT l.l_orderkey) AS total_orders,
        COUNT(DISTINCT o.o_custkey) AS customers_purchased,
        SUM(l.l_extendedprice) AS gross_extended_sales,
        SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue
    FROM tpch.lineitem AS l
    INNER JOIN tpch.orders AS o
        ON l.l_orderkey = o.o_orderkey
    GROUP BY l.l_partkey
),
product_suppliers AS (
    SELECT
        ps.ps_partkey AS product_key,
        COUNT(DISTINCT ps.ps_suppkey) AS supplier_count
    FROM tpch.partsupp AS ps
    GROUP BY ps.ps_partkey
)
SELECT
    p.p_partkey AS product_key,
    p.p_name AS product_name,
    p.p_mfgr AS manufacturer,
    p.p_brand AS brand,
    p.p_type AS product_type,
    p.p_size AS product_size,
    p.p_container AS container,
    COALESCE(s.total_quantity_sold, 0) AS total_quantity_sold,
    COALESCE(s.total_order_lines, 0) AS total_order_lines,
    COALESCE(s.total_orders, 0) AS total_orders,
    COALESCE(s.customers_purchased, 0) AS customers_purchased,
    COALESCE(s.gross_extended_sales, 0) AS gross_extended_sales,
    COALESCE(s.net_revenue, 0) AS net_revenue,
    ROUND(
        s.gross_extended_sales / NULLIF(s.total_quantity_sold, 0),
        2
    ) AS average_selling_price,
    COALESCE(ps.supplier_count, 0) AS supplier_count
FROM tpch.part AS p
LEFT JOIN product_sales AS s
    ON p.p_partkey = s.product_key
LEFT JOIN product_suppliers AS ps
    ON p.p_partkey = ps.product_key;

COMMENT ON VIEW dashboard.vw_product_performance IS
    'Product-level sales and supplier metrics. Sales and supplier data are aggregated independently to prevent join multiplication. Monetary totals retain full precision.';
