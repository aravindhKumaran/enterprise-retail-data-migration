/*
Purpose:
    Verify primary keys, foreign keys, unique constraints,
    and check constraints for migration operational tables.
*/

-- 1. Primary keys and unique constraints
SELECT
    tc.TABLE_NAME,
    tc.CONSTRAINT_NAME,
    tc.CONSTRAINT_TYPE
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
WHERE tc.TABLE_SCHEMA = 'retail_ops'
  AND tc.TABLE_NAME IN (
      'migration_runs',
      'migration_table_audit'
  )
  AND tc.CONSTRAINT_TYPE IN (
      'PRIMARY KEY',
      'UNIQUE'
  )
ORDER BY
    tc.TABLE_NAME,
    tc.CONSTRAINT_TYPE,
    tc.CONSTRAINT_NAME;


-- 2. Foreign key relationship
SELECT
    fk.name AS foreign_key_name,
    OBJECT_SCHEMA_NAME(fk.parent_object_id) AS child_schema,
    OBJECT_NAME(fk.parent_object_id) AS child_table,
    COL_NAME(
        fkc.parent_object_id,
        fkc.parent_column_id
    ) AS child_column,
    OBJECT_SCHEMA_NAME(fk.referenced_object_id) AS parent_schema,
    OBJECT_NAME(fk.referenced_object_id) AS parent_table,
    COL_NAME(
        fkc.referenced_object_id,
        fkc.referenced_column_id
    ) AS parent_column
FROM sys.foreign_keys fk
INNER JOIN sys.foreign_key_columns fkc
    ON fk.object_id = fkc.constraint_object_id
WHERE fk.parent_object_id IN (
    OBJECT_ID('retail_ops.migration_runs'),
    OBJECT_ID('retail_ops.migration_table_audit')
);


-- 3. Check constraints
SELECT
    TABLE_NAME = OBJECT_NAME(parent_object_id),
    CONSTRAINT_NAME = name,
    DEFINITION = definition,
    IS_DISABLED = is_disabled
FROM sys.check_constraints
WHERE parent_object_id IN (
    OBJECT_ID('retail_ops.migration_runs'),
    OBJECT_ID('retail_ops.migration_table_audit')
)
ORDER BY TABLE_NAME, CONSTRAINT_NAME;
