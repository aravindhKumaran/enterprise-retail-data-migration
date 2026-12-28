SELECT
    schemaname AS schema_name,
    viewname AS view_name,
    definition
FROM pg_views
WHERE schemaname = 'tpch'
ORDER BY viewname;


SELECT
    schemaname AS schema_name,
    matviewname AS view_name,
    definition
FROM pg_matviews
WHERE schemaname = 'tpch'
ORDER BY matviewname;