SELECT
    tbl.relname AS table_name,
    con.conname AS constraint_name,
    CASE con.contype
        WHEN 'p' THEN 'PRIMARY KEY'
        WHEN 'f' THEN 'FOREIGN KEY'
        WHEN 'u' THEN 'UNIQUE'
        WHEN 'c' THEN 'CHECK'
        WHEN 'x' THEN 'EXCLUSION'
    END AS constraint_type,
    src_col.attname AS column_name,
    ref_tbl.relname AS referenced_table,
    ref_col.attname AS referenced_column,
    key_col.ordinality AS key_position,
    con.convalidated AS is_validated,
    pg_get_constraintdef(con.oid) AS constraint_definition
FROM pg_constraint con
JOIN pg_class tbl
    ON tbl.oid = con.conrelid
JOIN pg_namespace ns
    ON ns.oid = tbl.relnamespace
LEFT JOIN pg_class ref_tbl
    ON ref_tbl.oid = con.confrelid
LEFT JOIN LATERAL
    unnest(con.conkey) WITH ORDINALITY
    AS key_col(attnum, ordinality)
    ON TRUE
LEFT JOIN pg_attribute src_col
    ON src_col.attrelid = tbl.oid
    AND src_col.attnum = key_col.attnum
LEFT JOIN LATERAL
    unnest(con.confkey) WITH ORDINALITY
    AS ref_key(attnum, ordinality)
    ON ref_key.ordinality = key_col.ordinality
LEFT JOIN pg_attribute ref_col
    ON ref_col.attrelid = ref_tbl.oid
    AND ref_col.attnum = ref_key.attnum
WHERE ns.nspname = 'tpch'
ORDER BY
    tbl.relname,
    constraint_type,
    con.conname,
    key_col.ordinality;