
/*
Purpose:
    Create the operational schema for migration execution
    monitoring and audit tracking.

Target:
    Azure SQL Database - retail_modernized

Schema:
    retail_ops

Change:
    Initial creation of migration operational schema.
*/

IF NOT EXISTS (
    SELECT 1
    FROM INFORMATION_SCHEMA.SCHEMATA
    WHERE SCHEMA_NAME = 'retail_ops'
)
BEGIN
    EXEC('CREATE SCHEMA retail_ops');
END;
GO
