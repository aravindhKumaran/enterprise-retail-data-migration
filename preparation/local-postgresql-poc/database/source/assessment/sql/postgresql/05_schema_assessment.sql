-- STEP 5.2: DATA TYPE DISTRIBUTION

SELECT
    table_schema,
    data_type,
    COUNT(*) AS column_count
FROM information_schema.columns
WHERE table_schema IN (
    'tpch',
    'retail_ops',
    'dashboard'
)
GROUP BY
    table_schema,
    data_type
ORDER BY
    table_schema,
    data_type;


-- SCHEMA-EV-002: NUMERIC COLUMN PRECISION INVENTORY

SELECT
    table_schema,
    table_name,
    column_name,
    data_type,
    numeric_precision,
    numeric_scale,
    is_nullable
FROM information_schema.columns
WHERE table_schema IN (
    'tpch',
    'retail_ops',
    'dashboard'
)
AND data_type = 'numeric'
ORDER BY
    table_schema,
    table_name,
    ordinal_position;

-- SCHEMA-EV-003: REPORTING VIEW DEFINITIONS

SELECT
    schemaname AS schema_name,
    viewname AS view_name,
    definition AS view_definition
FROM pg_views
WHERE schemaname = 'dashboard'
ORDER BY viewname;


-- SCHEMA-EV-004: CONSTRAINT INVENTORY

SELECT
    n.nspname AS schema_name,
    c.relname AS table_name,
    con.conname AS constraint_name,
    CASE con.contype
        WHEN 'p' THEN 'PRIMARY KEY'
        WHEN 'f' THEN 'FOREIGN KEY'
        WHEN 'u' THEN 'UNIQUE'
        WHEN 'c' THEN 'CHECK'
        WHEN 'x' THEN 'EXCLUSION'
        ELSE con.contype::text
    END AS constraint_type,
    pg_get_constraintdef(con.oid) AS constraint_definition,
    con.convalidated AS is_validated
FROM pg_constraint con
JOIN pg_class c
    ON con.conrelid = c.oid
JOIN pg_namespace n
    ON c.relnamespace = n.oid
WHERE n.nspname IN (
    'tpch',
    'retail_ops'
)
ORDER BY
    n.nspname,
    c.relname,
    constraint_type,
    con.conname;


-- SCHEMA-EV-005: INDEX INVENTORY

SELECT
    schemaname AS schema_name,
    tablename AS table_name,
    indexname AS index_name,
    indexdef AS index_definition
FROM pg_indexes
WHERE schemaname IN (
    'tpch',
    'retail_ops'
)
ORDER BY
    schemaname,
    tablename,
    indexname;


-- SCHEMA-EV-006: SEQUENCE INVENTORY

SELECT
    schemaname AS schema_name,
    sequencename AS sequence_name,
    data_type,
    start_value,
    min_value,
    max_value,
    increment_by,
    cycle,
    cache_size,
    last_value
FROM pg_sequences
WHERE schemaname IN (
    'tpch',
    'retail_ops'
)
ORDER BY
    schemaname,
    sequencename;


-- SCHEMA-EV-007: COLUMN DEFAULT AND IDENTITY INVENTORY

SELECT
    table_schema,
    table_name,
    column_name,
    data_type,
    column_default,
    is_identity,
    identity_generation
FROM information_schema.columns
WHERE table_schema IN (
    'tpch',
    'retail_ops'
)
AND (
    column_default IS NOT NULL
    OR is_identity = 'YES'
)
ORDER BY
    table_schema,
    table_name,
    ordinal_position;


-- SCHEMA-EV-008: TRIGGER INVENTORY

SELECT
    event_object_schema AS schema_name,
    event_object_table AS table_name,
    trigger_name,
    event_manipulation,
    action_timing,
    action_orientation,
    action_statement
FROM information_schema.triggers
WHERE event_object_schema IN (
    'tpch',
    'retail_ops'
)
ORDER BY
    event_object_schema,
    event_object_table,
    trigger_name,
    event_manipulation;

-- SCHEMA-EV-009: ROUTINE INVENTORY

SELECT
    routine_schema,
    routine_name,
    routine_type,
    data_type AS return_data_type,
    external_language,
    routine_definition
FROM information_schema.routines
WHERE routine_schema IN (
    'tpch',
    'retail_ops',
    'dashboard'
)
ORDER BY
    routine_schema,
    routine_name;


-- SCHEMA-EV-010: EXTENSION INVENTORY

SELECT
    e.extname AS extension_name,
    e.extversion AS extension_version,
    n.nspname AS extension_schema,
    e.extrelocatable AS is_relocatable
FROM pg_extension e
JOIN pg_namespace n
    ON e.extnamespace = n.oid
ORDER BY
    e.extname;


-- SCHEMA-EV-011: OBJECT DEPENDENCY INVENTORY

SELECT
    dependent_ns.nspname AS dependent_schema,
    dependent_view.relname AS dependent_object,
    referenced_ns.nspname AS referenced_schema,
    referenced_object.relname AS referenced_object,
    referenced_object.relkind AS referenced_object_type
FROM pg_depend d
JOIN pg_rewrite r
    ON d.objid = r.oid
JOIN pg_class dependent_view
    ON r.ev_class = dependent_view.oid
JOIN pg_namespace dependent_ns
    ON dependent_view.relnamespace = dependent_ns.oid
JOIN pg_class referenced_object
    ON d.refobjid = referenced_object.oid
JOIN pg_namespace referenced_ns
    ON referenced_object.relnamespace = referenced_ns.oid
WHERE dependent_ns.nspname IN (
    'dashboard',
    'tpch',
    'retail_ops'
)
AND referenced_ns.nspname IN (
    'dashboard',
    'tpch',
    'retail_ops'
)
AND dependent_view.relkind = 'v'
AND referenced_object.relkind IN ('r', 'v', 'm', 'f')
AND dependent_view.oid <> referenced_object.oid
GROUP BY
    dependent_ns.nspname,
    dependent_view.relname,
    referenced_ns.nspname,
    referenced_object.relname,
    referenced_object.relkind
ORDER BY
    dependent_ns.nspname,
    dependent_view.relname,
    referenced_ns.nspname,
    referenced_object.relname;


-- SCHEMA-EV-012: CHARACTER COLUMN LENGTH INVENTORY

SELECT
    table_schema,
    table_name,
    column_name,
    data_type,
    character_maximum_length,
    is_nullable
FROM information_schema.columns
WHERE table_schema IN (
    'tpch',
    'retail_ops',
    'dashboard'
)
AND data_type IN (
    'character',
    'character varying',
    'text'
)
ORDER BY
    table_schema,
    table_name,
    ordinal_position;