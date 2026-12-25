SELECT
    trigger_schema,
    event_object_table AS table_name,
    trigger_name,
    event_manipulation,
    action_timing,
    action_orientation,
    action_statement
FROM information_schema.triggers
WHERE trigger_schema = 'tpch'
ORDER BY
    event_object_table,
    trigger_name,
    event_manipulation;