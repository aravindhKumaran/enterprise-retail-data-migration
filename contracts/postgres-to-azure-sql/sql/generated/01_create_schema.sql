/*
===============================================================================
RETAIL DATA PLATFORM MODERNIZATION
Target schema creation
Target database: retail_modernized
===============================================================================
*/

IF SCHEMA_ID(N'retail') IS NULL
BEGIN
    EXEC(N'CREATE SCHEMA [retail]');
END;

SELECT
    s.name AS schema_name,
    USER_NAME(s.principal_id) AS schema_owner
FROM sys.schemas s
WHERE s.name = 'retail';
