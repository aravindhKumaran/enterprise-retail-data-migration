/*
Purpose:
    Verify the columns, data types, nullability and
    default constraints of the migration runs table.
*/

SELECT
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'retail_ops'
  AND TABLE_NAME = 'migration_runs'
ORDER BY ORDINAL_POSITION;
