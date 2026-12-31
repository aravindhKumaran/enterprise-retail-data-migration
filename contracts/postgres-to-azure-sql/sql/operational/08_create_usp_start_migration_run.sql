/*
Purpose:
    Create a stored procedure to initialize an overall
    PostgreSQL-to-Azure-SQL migration execution.

Procedure:
    retail_ops.usp_start_migration_run

Input:
    ADF master pipeline Run ID and migration metadata.

Output:
    Initialized migration run ID.

Behavior:
    - Inserts one migration execution record.
    - Sets initial status to RUNNING.
    - Captures execution start timestamp.
*/

CREATE OR ALTER PROCEDURE retail_ops.usp_start_migration_run
(
    @migration_run_id UNIQUEIDENTIFIER,
    @migration_name VARCHAR(200),
    @migration_type VARCHAR(30),
    @source_system VARCHAR(100),
    @source_database VARCHAR(128),
    @target_system VARCHAR(100),
    @target_database VARCHAR(128)
)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @migration_run_id IS NULL
        THROW 50001, 'Migration run ID cannot be NULL.', 1;

    IF NULLIF(LTRIM(RTRIM(@migration_name)), '') IS NULL
        THROW 50002, 'Migration name cannot be empty.', 1;

    IF @migration_type NOT IN ('FULL', 'INCREMENTAL', 'CDC')
        THROW 50003, 'Invalid migration type.', 1;

    IF EXISTS (
        SELECT 1
        FROM retail_ops.migration_runs
        WHERE migration_run_id = @migration_run_id
    )
        THROW 50004, 'Migration run ID already exists.', 1;

    INSERT INTO retail_ops.migration_runs
    (
        migration_run_id,
        migration_name,
        migration_type,
        source_system,
        source_database,
        target_system,
        target_database,
        start_time,
        status
    )
    VALUES
    (
        @migration_run_id,
        @migration_name,
        @migration_type,
        @source_system,
        @source_database,
        @target_system,
        @target_database,
        SYSDATETIMEOFFSET(),
        'RUNNING'
    );

    SELECT
        migration_run_id,
        status,
        start_time
    FROM retail_ops.migration_runs
    WHERE migration_run_id = @migration_run_id;
END;
GO
