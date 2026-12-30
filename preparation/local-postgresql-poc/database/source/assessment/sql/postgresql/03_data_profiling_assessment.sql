-- ============================================================
-- PROF-EV-001: NOT NULL Column Profiling
-- Purpose:
-- Identify records containing NULL values in columns
-- defined as NOT NULL in the source schema.
-- Scope: Eight core TPC-H tables.
-- ============================================================

SELECT
    'customer' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (
        WHERE c_custkey IS NULL
           OR c_name IS NULL
           OR c_address IS NULL
           OR c_nationkey IS NULL
           OR c_phone IS NULL
           OR c_acctbal IS NULL
           OR c_mktsegment IS NULL
           OR c_comment IS NULL
    ) AS null_affected_records,
    SUM(
        (c_custkey IS NULL)::INT +
        (c_name IS NULL)::INT +
        (c_address IS NULL)::INT +
        (c_nationkey IS NULL)::INT +
        (c_phone IS NULL)::INT +
        (c_acctbal IS NULL)::INT +
        (c_mktsegment IS NULL)::INT +
        (c_comment IS NULL)::INT
    ) AS total_null_values
FROM tpch.customer

UNION ALL

SELECT
    'orders',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE o_orderkey IS NULL
           OR o_custkey IS NULL
           OR o_orderstatus IS NULL
           OR o_totalprice IS NULL
           OR o_orderdate IS NULL
           OR o_orderpriority IS NULL
           OR o_clerk IS NULL
           OR o_shippriority IS NULL
           OR o_comment IS NULL
    ),
    SUM(
        (o_orderkey IS NULL)::INT +
        (o_custkey IS NULL)::INT +
        (o_orderstatus IS NULL)::INT +
        (o_totalprice IS NULL)::INT +
        (o_orderdate IS NULL)::INT +
        (o_orderpriority IS NULL)::INT +
        (o_clerk IS NULL)::INT +
        (o_shippriority IS NULL)::INT +
        (o_comment IS NULL)::INT
    )
FROM tpch.orders

UNION ALL

SELECT
    'lineitem',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE l_orderkey IS NULL
           OR l_partkey IS NULL
           OR l_suppkey IS NULL
           OR l_linenumber IS NULL
           OR l_quantity IS NULL
           OR l_extendedprice IS NULL
           OR l_discount IS NULL
           OR l_tax IS NULL
           OR l_returnflag IS NULL
           OR l_linestatus IS NULL
           OR l_shipdate IS NULL
           OR l_commitdate IS NULL
           OR l_receiptdate IS NULL
           OR l_shipinstruct IS NULL
           OR l_shipmode IS NULL
           OR l_comment IS NULL
    ),
    SUM(
        (l_orderkey IS NULL)::INT +
        (l_partkey IS NULL)::INT +
        (l_suppkey IS NULL)::INT +
        (l_linenumber IS NULL)::INT +
        (l_quantity IS NULL)::INT +
        (l_extendedprice IS NULL)::INT +
        (l_discount IS NULL)::INT +
        (l_tax IS NULL)::INT +
        (l_returnflag IS NULL)::INT +
        (l_linestatus IS NULL)::INT +
        (l_shipdate IS NULL)::INT +
        (l_commitdate IS NULL)::INT +
        (l_receiptdate IS NULL)::INT +
        (l_shipinstruct IS NULL)::INT +
        (l_shipmode IS NULL)::INT +
        (l_comment IS NULL)::INT
    )
FROM tpch.lineitem

UNION ALL

SELECT
    'nation',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE n_nationkey IS NULL
           OR n_name IS NULL
           OR n_regionkey IS NULL
    ),
    SUM(
        (n_nationkey IS NULL)::INT +
        (n_name IS NULL)::INT +
        (n_regionkey IS NULL)::INT
    )
FROM tpch.nation

UNION ALL

SELECT
    'part',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE p_partkey IS NULL
           OR p_name IS NULL
           OR p_mfgr IS NULL
           OR p_brand IS NULL
           OR p_type IS NULL
           OR p_size IS NULL
           OR p_container IS NULL
           OR p_retailprice IS NULL
           OR p_comment IS NULL
    ),
    SUM(
        (p_partkey IS NULL)::INT +
        (p_name IS NULL)::INT +
        (p_mfgr IS NULL)::INT +
        (p_brand IS NULL)::INT +
        (p_type IS NULL)::INT +
        (p_size IS NULL)::INT +
        (p_container IS NULL)::INT +
        (p_retailprice IS NULL)::INT +
        (p_comment IS NULL)::INT
    )
FROM tpch.part

UNION ALL

SELECT
    'partsupp',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE ps_partkey IS NULL
           OR ps_suppkey IS NULL
           OR ps_availqty IS NULL
           OR ps_supplycost IS NULL
           OR ps_comment IS NULL
    ),
    SUM(
        (ps_partkey IS NULL)::INT +
        (ps_suppkey IS NULL)::INT +
        (ps_availqty IS NULL)::INT +
        (ps_supplycost IS NULL)::INT +
        (ps_comment IS NULL)::INT
    )
FROM tpch.partsupp

UNION ALL

SELECT
    'region',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE r_regionkey IS NULL
           OR r_name IS NULL
    ),
    SUM(
        (r_regionkey IS NULL)::INT +
        (r_name IS NULL)::INT
    )
FROM tpch.region

UNION ALL

SELECT
    'supplier',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE s_suppkey IS NULL
           OR s_name IS NULL
           OR s_address IS NULL
           OR s_nationkey IS NULL
           OR s_phone IS NULL
           OR s_acctbal IS NULL
           OR s_comment IS NULL
    ),
    SUM(
        (s_suppkey IS NULL)::INT +
        (s_name IS NULL)::INT +
        (s_address IS NULL)::INT +
        (s_nationkey IS NULL)::INT +
        (s_phone IS NULL)::INT +
        (s_acctbal IS NULL)::INT +
        (s_comment IS NULL)::INT
    )
FROM tpch.supplier

ORDER BY table_name;

-- PROF-EV-002: Duplicate Key Profiling
-- Identifies duplicate primary-key groups across the eight core TPCH tables.

WITH customer_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.customer
    GROUP BY c_custkey
    HAVING COUNT(*) > 1
),

orders_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.orders
    GROUP BY o_orderkey
    HAVING COUNT(*) > 1
),

lineitem_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.lineitem
    GROUP BY l_orderkey, l_linenumber
    HAVING COUNT(*) > 1
),

supplier_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.supplier
    GROUP BY s_suppkey
    HAVING COUNT(*) > 1
),

part_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.part
    GROUP BY p_partkey
    HAVING COUNT(*) > 1
),

partsupp_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.partsupp
    GROUP BY ps_partkey, ps_suppkey
    HAVING COUNT(*) > 1
),

nation_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.nation
    GROUP BY n_nationkey
    HAVING COUNT(*) > 1
),

region_duplicates AS (
    SELECT COUNT(*) AS group_count
    FROM tpch.region
    GROUP BY r_regionkey
    HAVING COUNT(*) > 1
)

SELECT
    table_name,
    COALESCE(duplicate_key_groups, 0) AS duplicate_key_groups,
    COALESCE(duplicate_affected_records, 0) AS duplicate_affected_records,
    COALESCE(excess_duplicate_rows, 0) AS excess_duplicate_rows
FROM (
    SELECT
        'customer' AS table_name,
        COUNT(*) AS duplicate_key_groups,
        SUM(group_count) AS duplicate_affected_records,
        SUM(group_count - 1) AS excess_duplicate_rows
    FROM customer_duplicates

    UNION ALL

    SELECT
        'orders',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM orders_duplicates

    UNION ALL

    SELECT
        'lineitem',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM lineitem_duplicates

    UNION ALL

    SELECT
        'supplier',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM supplier_duplicates

    UNION ALL

    SELECT
        'part',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM part_duplicates

    UNION ALL

    SELECT
        'partsupp',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM partsupp_duplicates

    UNION ALL

    SELECT
        'nation',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM nation_duplicates

    UNION ALL

    SELECT
        'region',
        COUNT(*),
        SUM(group_count),
        SUM(group_count - 1)
    FROM region_duplicates
) x
ORDER BY table_name;


-- ============================================================
-- PROF-EV-003: CATEGORICAL DOMAIN INSPECTION
-- Purpose:
-- Inspect distinct categorical values and their record counts
-- across the core TPCH business tables.
-- ============================================================

-- 1. Customer market segment
SELECT
    'customer.c_mktsegment' AS column_name,
    BTRIM(c_mktsegment) AS observed_value,
    COUNT(*) AS record_count
FROM tpch.customer
GROUP BY BTRIM(c_mktsegment)

UNION ALL

-- 2. Order status
SELECT
    'orders.o_orderstatus',
    BTRIM(o_orderstatus),
    COUNT(*)
FROM tpch.orders
GROUP BY BTRIM(o_orderstatus)

UNION ALL

-- 3. Order priority
SELECT
    'orders.o_orderpriority',
    BTRIM(o_orderpriority),
    COUNT(*)
FROM tpch.orders
GROUP BY BTRIM(o_orderpriority)

UNION ALL

-- 4. Lineitem return flag
SELECT
    'lineitem.l_returnflag',
    BTRIM(l_returnflag),
    COUNT(*)
FROM tpch.lineitem
GROUP BY BTRIM(l_returnflag)

UNION ALL

-- 5. Lineitem status
SELECT
    'lineitem.l_linestatus',
    BTRIM(l_linestatus),
    COUNT(*)
FROM tpch.lineitem
GROUP BY BTRIM(l_linestatus)

UNION ALL

-- 6. Lineitem shipping instruction
SELECT
    'lineitem.l_shipinstruct',
    BTRIM(l_shipinstruct),
    COUNT(*)
FROM tpch.lineitem
GROUP BY BTRIM(l_shipinstruct)

UNION ALL

-- 7. Lineitem shipping mode
SELECT
    'lineitem.l_shipmode',
    BTRIM(l_shipmode),
    COUNT(*)
FROM tpch.lineitem
GROUP BY BTRIM(l_shipmode)

UNION ALL

-- 8. Part container
SELECT
    'part.p_container',
    BTRIM(p_container),
    COUNT(*)
FROM tpch.part
GROUP BY BTRIM(p_container)

ORDER BY column_name, observed_value;


-- PROF-EV-003: Numeric Domain Inspection

SELECT
    'part.p_size' AS column_name,
    MIN(p_size) AS minimum_value,
    MAX(p_size) AS maximum_value,
    COUNT(*) FILTER (WHERE p_size < 1 OR p_size > 50)
        AS out_of_range_records
FROM tpch.part

UNION ALL

SELECT
    'part.p_retailprice',
    MIN(p_retailprice),
    MAX(p_retailprice),
    COUNT(*) FILTER (WHERE p_retailprice <= 0)
FROM tpch.part

UNION ALL

SELECT
    'lineitem.l_quantity',
    MIN(l_quantity),
    MAX(l_quantity),
    COUNT(*) FILTER (WHERE l_quantity < 1 OR l_quantity > 50)
FROM tpch.lineitem

UNION ALL

SELECT
    'lineitem.l_discount',
    MIN(l_discount),
    MAX(l_discount),
    COUNT(*) FILTER (WHERE l_discount < 0 OR l_discount > 0.10)
FROM tpch.lineitem

UNION ALL

SELECT
    'lineitem.l_tax',
    MIN(l_tax),
    MAX(l_tax),
    COUNT(*) FILTER (WHERE l_tax < 0 OR l_tax > 0.08)
FROM tpch.lineitem

UNION ALL

SELECT
    'partsupp.ps_availqty',
    MIN(ps_availqty),
    MAX(ps_availqty),
    COUNT(*) FILTER (WHERE ps_availqty < 1 OR ps_availqty > 9999)
FROM tpch.partsupp

UNION ALL

SELECT
    'partsupp.ps_supplycost',
    MIN(ps_supplycost),
    MAX(ps_supplycost),
    COUNT(*) FILTER (WHERE ps_supplycost <= 0)
FROM tpch.partsupp

UNION ALL

SELECT
    'orders.o_totalprice',
    MIN(o_totalprice),
    MAX(o_totalprice),
    COUNT(*) FILTER (WHERE o_totalprice <= 0)
FROM tpch.orders

ORDER BY column_name;

-- ============================================================
-- PROF-EV-003: DATE CONSISTENCY INSPECTION
-- Purpose:
-- Identify date relationship violations between orders
-- and their associated line items.
-- ============================================================

SELECT
    'lineitem.l_shipdate_vs_orders.o_orderdate'
        AS validation_rule,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE l.l_shipdate < o.o_orderdate
    ) AS invalid_records
FROM tpch.lineitem l
JOIN tpch.orders o
    ON l.l_orderkey = o.o_orderkey

UNION ALL

SELECT
    'lineitem.l_commitdate_vs_orders.o_orderdate',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE l.l_commitdate < o.o_orderdate
    )
FROM tpch.lineitem l
JOIN tpch.orders o
    ON l.l_orderkey = o.o_orderkey

UNION ALL

SELECT
    'lineitem.l_receiptdate_vs_orders.o_orderdate',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE l.l_receiptdate < o.o_orderdate
    )
FROM tpch.lineitem l
JOIN tpch.orders o
    ON l.l_orderkey = o.o_orderkey

UNION ALL

SELECT
    'lineitem.l_receiptdate_vs_l_shipdate',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE l.l_receiptdate < l.l_shipdate
    )
FROM tpch.lineitem l

ORDER BY validation_rule;


-- PROF-EV-003: EXTENDED PRICE CONSISTENCY INSPECTION

SELECT
    'lineitem.l_extendedprice_vs_part_price' AS validation_rule,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE ABS(
            l.l_extendedprice -
            (l.l_quantity * p.p_retailprice)
        ) > 0.01
    ) AS invalid_records
FROM tpch.lineitem l
JOIN tpch.part p
    ON l.l_partkey = p.p_partkey;


-- PROF-EV-003: LINEITEM MONETARY CALCULATION INSPECTION

SELECT
    MIN(l_extendedprice * (1 - l_discount))
        AS min_discounted_price,
    MAX(l_extendedprice * (1 - l_discount))
        AS max_discounted_price,
    MIN(l_extendedprice * (1 - l_discount) * (1 + l_tax))
        AS min_price_after_tax,
    MAX(l_extendedprice * (1 - l_discount) * (1 + l_tax))
        AS max_price_after_tax
FROM tpch.lineitem;


-- PROF-EV-004: CONSOLIDATED REFERENTIAL INTEGRITY PROFILING

SELECT
    'customer.c_nationkey -> nation.n_nationkey' AS validation_rule,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE n.n_nationkey IS NULL
    ) AS orphan_records
FROM tpch.customer c
LEFT JOIN tpch.nation n
    ON c.c_nationkey = n.n_nationkey

UNION ALL

SELECT
    'orders.o_custkey -> customer.c_custkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE c.c_custkey IS NULL
    )
FROM tpch.orders o
LEFT JOIN tpch.customer c
    ON o.o_custkey = c.c_custkey

UNION ALL

SELECT
    'lineitem.l_orderkey -> orders.o_orderkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE o.o_orderkey IS NULL
    )
FROM tpch.lineitem l
LEFT JOIN tpch.orders o
    ON l.l_orderkey = o.o_orderkey

UNION ALL

SELECT
    'lineitem.l_partkey -> part.p_partkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE p.p_partkey IS NULL
    )
FROM tpch.lineitem l
LEFT JOIN tpch.part p
    ON l.l_partkey = p.p_partkey

UNION ALL

SELECT
    'lineitem.(l_partkey, l_suppkey) -> partsupp.(ps_partkey, ps_suppkey)',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE ps.ps_partkey IS NULL
    )
FROM tpch.lineitem l
LEFT JOIN tpch.partsupp ps
    ON l.l_partkey = ps.ps_partkey
   AND l.l_suppkey = ps.ps_suppkey

UNION ALL

SELECT
    'nation.n_regionkey -> region.r_regionkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE r.r_regionkey IS NULL
    )
FROM tpch.nation n
LEFT JOIN tpch.region r
    ON n.n_regionkey = r.r_regionkey

UNION ALL

SELECT
    'partsupp.ps_partkey -> part.p_partkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE p.p_partkey IS NULL
    )
FROM tpch.partsupp ps
LEFT JOIN tpch.part p
    ON ps.ps_partkey = p.p_partkey

UNION ALL

SELECT
    'partsupp.ps_suppkey -> supplier.s_suppkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE s.s_suppkey IS NULL
    )
FROM tpch.partsupp ps
LEFT JOIN tpch.supplier s
    ON ps.ps_suppkey = s.s_suppkey

UNION ALL

SELECT
    'supplier.s_nationkey -> nation.n_nationkey',
    COUNT(*),
    COUNT(*) FILTER (
        WHERE n.n_nationkey IS NULL
    )
FROM tpch.supplier s
LEFT JOIN tpch.nation n
    ON s.s_nationkey = n.n_nationkey

ORDER BY validation_rule;