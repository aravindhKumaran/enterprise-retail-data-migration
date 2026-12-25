SELECT
    current_database() AS database_name,
    pg_size_pretty(
        pg_database_size(current_database())
    ) AS database_size,
    pg_database_size(current_database()) AS database_size_bytes;


    SELECT
    schemaname AS schema_name,
    relname AS table_name,
    pg_size_pretty(
        pg_total_relation_size(
            schemaname || '.' || relname
        )
    ) AS total_size,
    pg_size_pretty(
        pg_relation_size(
            schemaname || '.' || relname
        )
    ) AS table_size,
    pg_size_pretty(
        pg_indexes_size(
            schemaname || '.' || relname
        )
    ) AS index_size
FROM pg_stat_user_tables
WHERE schemaname = 'tpch'
ORDER BY pg_total_relation_size(
    schemaname || '.' || relname
) DESC;


SELECT
    schemaname AS schema_name,
    relname AS table_name,
    n_live_tup AS estimated_rows,
    n_dead_tup AS estimated_dead_rows,
    last_analyze,
    last_autoanalyze
FROM pg_stat_user_tables
WHERE schemaname = 'tpch'
ORDER BY relname;


SELECT
    current_database() AS database_name,
    pg_database_size(current_database()) AS size_bytes,
    pg_size_pretty(
        pg_database_size(current_database())
    ) AS database_size;