SELECT
    table_schema,
    table_name,
    table_type
FROM information_schema.tables
WHERE table_catalog = 'retail_legacy' and table_schema in ('tpch','retail_ops','dashboard')
ORDER BY table_name;

SELECT
    schemaname,
    relname AS table_name,
    n_live_tup AS estimated_rows
FROM pg_stat_user_tables
WHERE schemaname = 'tpch'
ORDER BY relname;