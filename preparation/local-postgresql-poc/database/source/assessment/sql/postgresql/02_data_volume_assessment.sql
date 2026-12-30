
-- ============================================================
-- 02_DATA_VOLUME_ASSESSMENT.SQL
-- Source Database: retail_legacy
-- Database Platform: PostgreSQL
-- Assessment Section: Data Volume & Growth Analysis
-- ============================================================


-- ============================================================
-- QUERY 01: TABLE INVENTORY AND STORAGE ANALYSIS
-- Evidence ID: VOL-EV-002
-- Purpose:
--   Identify source tables and collect estimated row counts,
--   data size, index size and total relation size.
-- ============================================================

WITH table_inventory AS (
    SELECT
        schemaname AS schema_name,
        tablename AS table_name,
        pg_total_relation_size(
            quote_ident(schemaname) || '.' || quote_ident(tablename)
        ) AS total_size_bytes,
        pg_relation_size(
            quote_ident(schemaname) || '.' || quote_ident(tablename)
        ) AS data_size_bytes,
        pg_indexes_size(
            quote_ident(schemaname) || '.' || quote_ident(tablename)
        ) AS index_size_bytes,
        c.reltuples::BIGINT AS estimated_row_count
    FROM pg_tables t
    JOIN pg_class c
        ON c.relname = t.tablename
    JOIN pg_namespace n
        ON n.nspname = t.schemaname
       AND n.oid = c.relnamespace
    WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
)
SELECT
    current_database() AS database_name,
    schema_name,
    table_name,
    estimated_row_count,
    ROUND(data_size_bytes / 1024.0 / 1024.0, 3) AS data_size_mb,
    ROUND(index_size_bytes / 1024.0 / 1024.0, 3) AS index_size_mb,
    ROUND(total_size_bytes / 1024.0 / 1024.0, 3) AS total_size_mb,
    pg_size_pretty(total_size_bytes) AS total_size_readable
FROM table_inventory
ORDER BY schema_name, table_name;


-- ============================================================
-- QUERY 02: EXACT ROW COUNTS FOR CORE TABLES
-- Evidence ID: VOL-EV-003
-- Purpose:
--   Collect exact row counts for the eight core TPCH tables.
-- ============================================================

SELECT 'region' AS table_name, COUNT(*) AS exact_row_count
FROM tpch.region

UNION ALL
SELECT 'nation', COUNT(*) FROM tpch.nation

UNION ALL
SELECT 'supplier', COUNT(*) FROM tpch.supplier

UNION ALL
SELECT 'part', COUNT(*) FROM tpch.part

UNION ALL
SELECT 'partsupp', COUNT(*) FROM tpch.partsupp

UNION ALL
SELECT 'customer', COUNT(*) FROM tpch.customer

UNION ALL
SELECT 'orders', COUNT(*) FROM tpch.orders

UNION ALL
SELECT 'lineitem', COUNT(*) FROM tpch.lineitem

ORDER BY table_name;


-- ============================================================
-- QUERY 03: TOTAL DATABASE SIZE
-- Evidence ID: VOL-EV-001
-- Purpose:
--   Collect the total allocated size of the source database.
-- ============================================================

SELECT
    current_database() AS database_name,
    pg_database_size(current_database()) AS database_size_bytes,
    pg_size_pretty(
        pg_database_size(current_database())
    ) AS database_size;
