
/*
===============================================================================
RETAIL DATA PLATFORM MODERNIZATION
Azure SQL Target Metadata Inventory
Target database: retail_modernized
Target schema: retail

Purpose:
  1. Inventory target columns and data types.
  2. Inventory primary keys.
  3. Inventory foreign keys, including composite column mappings.
  4. Inventory default constraints.

Execution:
  Execute against retail_modernized.
  Compatible with DBeaver and Azure SQL Database.
===============================================================================
*/

-- ============================================================================
-- 1. COLUMN METADATA
-- ============================================================================

SELECT
    DB_NAME() AS database_name,
    s.name AS schema_name,
    t.name AS table_name,
    c.column_id AS ordinal_position,
    c.name AS column_name,
    ty.name AS data_type,

    CASE
        WHEN c.max_length = -1 THEN 'MAX'
        WHEN ty.name IN ('nvarchar', 'nchar')
            THEN CAST(c.max_length / 2 AS VARCHAR(20))
        WHEN ty.name IN ('varchar', 'char', 'varbinary', 'binary')
            THEN CAST(c.max_length AS VARCHAR(20))
        ELSE NULL
    END AS character_maximum_length,

    c.precision AS numeric_precision,
    c.scale AS numeric_scale,

    CASE
        WHEN c.is_nullable = 1 THEN 'YES'
        ELSE 'NO'
    END AS is_nullable,

    dc.definition AS default_definition

FROM sys.tables t
JOIN sys.schemas s
    ON t.schema_id = s.schema_id
JOIN sys.columns c
    ON t.object_id = c.object_id
JOIN sys.types ty
    ON c.user_type_id = ty.user_type_id
LEFT JOIN sys.default_constraints dc
    ON c.default_object_id = dc.object_id

WHERE s.name = 'retail'

ORDER BY
    t.name,
    c.column_id;


-- ============================================================================
-- 2. PRIMARY KEY METADATA
-- ============================================================================

SELECT
    s.name AS schema_name,
    t.name AS table_name,
    kc.name AS constraint_name,
    ic.key_ordinal AS key_ordinal,
    c.name AS column_name,
    kc.type_desc AS constraint_type

FROM sys.key_constraints kc
JOIN sys.tables t
    ON kc.parent_object_id = t.object_id
JOIN sys.schemas s
    ON t.schema_id = s.schema_id
JOIN sys.index_columns ic
    ON kc.parent_object_id = ic.object_id
   AND kc.unique_index_id = ic.index_id
JOIN sys.columns c
    ON ic.object_id = c.object_id
   AND ic.column_id = c.column_id

WHERE s.name = 'retail'
  AND kc.type = 'PK'
  AND ic.key_ordinal > 0

ORDER BY
    t.name,
    ic.key_ordinal;


-- ============================================================================
-- 3. FOREIGN KEY METADATA
-- ============================================================================

SELECT
    s.name AS schema_name,
    child_table.name AS child_table,
    fk.name AS constraint_name,
    fkc.constraint_column_id AS column_ordinal,
    child_column.name AS child_column,
    parent_table.name AS referenced_table,
    parent_column.name AS referenced_column,
    fk.update_referential_action_desc AS on_update_action,
    fk.delete_referential_action_desc AS on_delete_action,
    fk.is_disabled

FROM sys.foreign_keys fk
JOIN sys.tables child_table
    ON fk.parent_object_id = child_table.object_id
JOIN sys.schemas s
    ON child_table.schema_id = s.schema_id
JOIN sys.foreign_key_columns fkc
    ON fk.object_id = fkc.constraint_object_id
JOIN sys.columns child_column
    ON fkc.parent_object_id = child_column.object_id
   AND fkc.parent_column_id = child_column.column_id
JOIN sys.tables parent_table
    ON fkc.referenced_object_id = parent_table.object_id
JOIN sys.columns parent_column
    ON fkc.referenced_object_id = parent_column.object_id
   AND fkc.referenced_column_id = parent_column.column_id

WHERE s.name = 'retail'

ORDER BY
    child_table.name,
    fk.name,
    fkc.constraint_column_id;


-- ============================================================================
-- 4. DEFAULT CONSTRAINT METADATA
-- ============================================================================

SELECT
    s.name AS schema_name,
    t.name AS table_name,
    c.name AS column_name,
    dc.name AS constraint_name,
    dc.definition AS default_definition,
    dc.is_system_named

FROM sys.default_constraints dc
JOIN sys.tables t
    ON dc.parent_object_id = t.object_id
JOIN sys.schemas s
    ON t.schema_id = s.schema_id
JOIN sys.columns c
    ON dc.parent_object_id = c.object_id
   AND dc.parent_column_id = c.column_id

WHERE s.name = 'retail'

ORDER BY
    t.name,
    c.name;
