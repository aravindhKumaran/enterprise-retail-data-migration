SELECT
    routine_schema,
    routine_name,
    routine_type,
    data_type AS return_type,
    external_language,
    routine_definition
FROM information_schema.routines
WHERE routine_schema = 'tpch'
ORDER BY
    routine_type,
    routine_name;