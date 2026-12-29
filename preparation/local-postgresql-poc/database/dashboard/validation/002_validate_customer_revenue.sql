
-- CHECK 1: Customer count and uniqueness
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT customer_key) AS distinct_customers
FROM dashboard.vw_customer_revenue;


-- CHECK 2: Source-to-view aggregate reconciliation
SELECT
    (SELECT COUNT(*) FROM tpch.customer) AS source_customers,
    (SELECT COUNT(*) FROM dashboard.vw_customer_revenue) AS view_customers,

    (SELECT COUNT(DISTINCT o_orderkey) FROM tpch.orders) AS source_orders,
    (SELECT SUM(total_orders) FROM dashboard.vw_customer_revenue) AS view_orders,

    (SELECT COUNT(*) FROM tpch.lineitem) AS source_lines,
    (SELECT SUM(total_order_lines) FROM dashboard.vw_customer_revenue) AS view_lines,

    (SELECT ROUND(SUM(l_extendedprice * (1 - l_discount)), 2)
     FROM tpch.lineitem) AS source_net_revenue,

    (SELECT ROUND(SUM(net_revenue), 2)
     FROM dashboard.vw_customer_revenue) AS view_net_revenue;


-- CHECK 3: Customers without orders
SELECT
    COUNT(*) AS customers_without_orders
FROM dashboard.vw_customer_revenue
WHERE total_orders = 0;


-- CHECK 4: Inactive customers must have zero revenue
SELECT *
FROM dashboard.vw_customer_revenue
WHERE total_orders = 0
  AND (
      total_order_lines <> 0
      OR net_revenue <> 0
      OR gross_extended_sales <> 0
      OR first_order_date IS NOT NULL
      OR last_order_date IS NOT NULL
  );
