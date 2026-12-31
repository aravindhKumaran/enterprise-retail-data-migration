
-- ============================================================
-- RETAIL DATA PLATFORM MODERNIZATION
-- PostgreSQL Source Metadata Inventory
-- Source Database : retail_legacy
-- Source Schema   : tpch
-- Purpose         : Capture actual source metadata for migration
-- ============================================================

-- 1. COLUMN METADATA
SELECT
    c.table_name,
    c.ordinal_position,
    c.column_name,
    c.data_type,
    c.udt_name,
    c.character_maximum_length,
    c.numeric_precision,
    c.numeric_scale,
    c.is_nullable,
    c.column_default
FROM information_schema.columns c
WHERE c.table_schema = 'tpch'
  AND c.table_name IN (
      'customer',
      'orders',
      'lineitem',
      'nation',
      'part',
      'partsupp',
      'region',
      'supplier'
  )
ORDER BY
    c.table_name,
    c.ordinal_position;


-- 2. PRIMARY KEY METADATA
SELECT
    tc.table_name,
    tc.constraint_name,
    kcu.column_name,
    kcu.ordinal_position
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
    ON tc.constraint_catalog = kcu.constraint_catalog
   AND tc.constraint_schema = kcu.constraint_schema
   AND tc.constraint_name = kcu.constraint_name
   AND tc.table_name = kcu.table_name
WHERE tc.constraint_schema = 'tpch'
  AND tc.constraint_type = 'PRIMARY KEY'
ORDER BY
    tc.table_name,
    kcu.ordinal_position;


-- 3. FOREIGN KEY METADATA
SELECT
    tc.table_name AS source_table,
    tc.constraint_name,
    kcu.column_name AS source_column,
    ccu.table_schema AS referenced_schema,
    ccu.table_name AS referenced_table,
    ccu.column_name AS referenced_column,
    kcu.ordinal_position
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
    ON tc.constraint_catalog = kcu.constraint_catalog
   AND tc.constraint_schema = kcu.constraint_schema
   AND tc.constraint_name = kcu.constraint_name
   AND tc.table_name = kcu.table_name
JOIN information_schema.constraint_column_usage ccu
    ON tc.constraint_catalog = ccu.constraint_catalog
   AND tc.constraint_schema = ccu.constraint_schema
   AND tc.constraint_name = ccu.constraint_name
WHERE tc.constraint_schema = 'tpch'
  AND tc.constraint_type = 'FOREIGN KEY'
ORDER BY
    tc.table_name,
    tc.constraint_name,
    kcu.ordinal_position;


-- 4. TABLE ROW COUNTS
SELECT
    schemaname AS schema_name,
    relname AS table_name,
    n_live_tup AS estimated_live_rows
FROM pg_stat_user_tables
WHERE schemaname = 'tpch'
  AND relname IN (
      'customer',
      'orders',
      'lineitem',
      'nation',
      'part',
      'partsupp',
      'region',
      'supplier'
  )
ORDER BY relname;
