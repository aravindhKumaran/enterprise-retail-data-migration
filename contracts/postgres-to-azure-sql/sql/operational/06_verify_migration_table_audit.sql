/*
Purpose:
    Verify migration table audit columns and data types.
*/

SELECT
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'retail_ops'
  AND TABLE_NAME = 'migration_table_audit'
ORDER BY ORDINAL_POSITION;