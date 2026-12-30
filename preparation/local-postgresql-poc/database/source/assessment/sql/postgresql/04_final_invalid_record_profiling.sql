-- PROF-EV-005: FINAL INVALID-RECORD PROFILING

WITH invalid_records AS (

    -- CUSTOMER
    SELECT
        'customer' AS table_name,
        COUNT(*) FILTER (
            WHERE BTRIM(c_mktsegment) NOT IN (
                'AUTOMOBILE', 'BUILDING', 'FURNITURE',
                'HOUSEHOLD', 'MACHINERY'
            )
        ) AS invalid_record_count
    FROM tpch.customer

    UNION ALL

    -- ORDERS
    SELECT
        'orders',
        COUNT(*) FILTER (
            WHERE BTRIM(o_orderstatus) NOT IN ('F', 'O', 'P')
               OR BTRIM(o_orderpriority) NOT IN (
                    '1-URGENT', '2-HIGH', '3-MEDIUM',
                    '4-NOT SPECIFIED', '5-LOW'
               )
               OR o_totalprice <= 0
        )
    FROM tpch.orders

    UNION ALL

    -- LINEITEM
    SELECT
        'lineitem',
        COUNT(*) FILTER (
            WHERE BTRIM(l_returnflag) NOT IN ('A', 'N', 'R')
               OR BTRIM(l_linestatus) NOT IN ('F', 'O')
               OR BTRIM(l_shipinstruct) NOT IN (
                    'COLLECT COD', 'DELIVER IN PERSON',
                    'NONE', 'TAKE BACK RETURN'
               )
               OR BTRIM(l_shipmode) NOT IN (
                    'AIR', 'FOB', 'MAIL', 'RAIL',
                    'REG AIR', 'SHIP', 'TRUCK'
               )
               OR l_quantity NOT BETWEEN 1 AND 50
               OR l_discount NOT BETWEEN 0 AND 0.10
               OR l_tax NOT BETWEEN 0 AND 0.08
               OR l_shipdate < o.o_orderdate
               OR l_commitdate < o.o_orderdate
               OR l_receiptdate < l_shipdate
               OR ABS(
                    l_extendedprice -
                    (l_quantity * p.p_retailprice)
               ) > 0.01
        )
    FROM tpch.lineitem l
    JOIN tpch.orders o
        ON l.l_orderkey = o.o_orderkey
    JOIN tpch.part p
        ON l.l_partkey = p.p_partkey

    UNION ALL

    -- PART
    SELECT
        'part',
        COUNT(*) FILTER (
            WHERE p_size NOT BETWEEN 1 AND 50
               OR p_retailprice <= 0
               OR NOT (
                    BTRIM(p_container) LIKE 'SM %'
                    OR BTRIM(p_container) LIKE 'MED %'
                    OR BTRIM(p_container) LIKE 'LG %'
                    OR BTRIM(p_container) LIKE 'JUMBO %'
                    OR BTRIM(p_container) LIKE 'WRAP %'
               )
        )
    FROM tpch.part

    UNION ALL

    -- PARTSUPP
    SELECT
        'partsupp',
        COUNT(*) FILTER (
            WHERE ps_availqty NOT BETWEEN 1 AND 9999
               OR ps_supplycost <= 0
        )
    FROM tpch.partsupp

    UNION ALL

	-- SUPPLIER
	SELECT
	    'supplier' AS table_name,
	    COUNT(*) FILTER (
	        WHERE FALSE
	    ) AS invalid_record_count
	FROM tpch.supplier
	
	UNION ALL
	
	-- NATION
	SELECT
	    'nation',
	    COUNT(*) FILTER (
	        WHERE FALSE
	    )
	FROM tpch.nation
	
	UNION ALL
	
	-- REGION
	SELECT
	    'region',
	    COUNT(*) FILTER (
	        WHERE FALSE
	    )
	FROM tpch.region
)

SELECT
    table_name,
    invalid_record_count
FROM invalid_records
ORDER BY table_name;