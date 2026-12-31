CREATE OR ALTER PROCEDURE retail_ops.usp_start_migration_table_audit
(
    @migration_run_id UNIQUEIDENTIFIER,
    @source_schema VARCHAR(128),
    @source_table VARCHAR(128),
    @target_schema VARCHAR(128),
    @target_table VARCHAR(128)
)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @migration_run_id IS NULL
        THROW 50021, 'Migration run ID cannot be NULL.', 1;

    IF NULLIF(LTRIM(RTRIM(@source_schema)), '') IS NULL
        THROW 50022, 'Source schema cannot be empty.', 1;

    IF NULLIF(LTRIM(RTRIM(@source_table)), '') IS NULL
        THROW 50023, 'Source table cannot be empty.', 1;

    IF NULLIF(LTRIM(RTRIM(@target_schema)), '') IS NULL
        THROW 50024, 'Target schema cannot be empty.', 1;

    IF NULLIF(LTRIM(RTRIM(@target_table)), '') IS NULL
        THROW 50025, 'Target table cannot be empty.', 1;

    IF NOT EXISTS
    (
        SELECT 1
        FROM retail_ops.migration_runs
        WHERE migration_run_id = @migration_run_id
          AND status = 'RUNNING'
    )
        THROW 50026,
            'Migration run does not exist or is not currently RUNNING.',
            1;

    IF EXISTS
    (
        SELECT 1
        FROM retail_ops.migration_table_audit
        WHERE migration_run_id = @migration_run_id
          AND source_schema = @source_schema
          AND source_table = @source_table
    )
        THROW 50027,
            'A table audit record already exists for this migration run and source table.',
            1;

    DECLARE @table_audit_id UNIQUEIDENTIFIER = NEWID();

    INSERT INTO retail_ops.migration_table_audit
    (
        table_audit_id,
        migration_run_id,
        source_schema,
        source_table,
        target_schema,
        target_table,
        start_time,
        status
    )
    VALUES
    (
        @table_audit_id,
        @migration_run_id,
        @source_schema,
        @source_table,
        @target_schema,
        @target_table,
        SYSDATETIMEOFFSET(),
        'RUNNING'
    );

    SELECT
        table_audit_id,
        migration_run_id,
        source_schema,
        source_table,
        target_schema,
        target_table,
        start_time,
        status
    FROM retail_ops.migration_table_audit
    WHERE table_audit_id = @table_audit_id;
END;
GO