CREATE OR ALTER PROCEDURE retail_ops.usp_complete_migration_table_audit
(
    @migration_run_id UNIQUEIDENTIFIER,
    @source_schema VARCHAR(128),
    @source_table VARCHAR(128),
    @status VARCHAR(20),
    @rows_read BIGINT,
    @rows_written BIGINT,
    @error_code VARCHAR(100) = NULL,
    @error_message NVARCHAR(MAX) = NULL
)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @migration_run_id IS NULL
        THROW 50031, 'Migration run ID cannot be NULL.', 1;

    IF NULLIF(LTRIM(RTRIM(@source_schema)), '') IS NULL
        THROW 50032, 'Source schema cannot be empty.', 1;

    IF NULLIF(LTRIM(RTRIM(@source_table)), '') IS NULL
        THROW 50033, 'Source table cannot be empty.', 1;

    IF @status IS NULL OR @status NOT IN
        ('SUCCEEDED', 'FAILED', 'CANCELLED')
        THROW 50034, 'Invalid table audit status.', 1;

    IF @rows_read IS NULL OR @rows_read < 0
        THROW 50035, 'Rows read cannot be NULL or negative.', 1;

    IF @rows_written IS NULL OR @rows_written < 0
        THROW 50036, 'Rows written cannot be NULL or negative.', 1;

    UPDATE retail_ops.migration_table_audit
    SET
        end_time = SYSDATETIMEOFFSET(),
        status = @status,
        rows_read = @rows_read,
        rows_written = @rows_written,
        error_code = @error_code,
        error_message = @error_message,
        updated_at = SYSDATETIMEOFFSET()
    WHERE migration_run_id = @migration_run_id
      AND source_schema = @source_schema
      AND source_table = @source_table
      AND status = 'RUNNING';

    IF @@ROWCOUNT = 0
        THROW 50037,
            'Table audit record does not exist or is not currently RUNNING.',
            1;

    SELECT
        table_audit_id,
        migration_run_id,
        source_schema,
        source_table,
        status,
        start_time,
        end_time,
        rows_read,
        rows_written,
        error_code,
        error_message
    FROM retail_ops.migration_table_audit
    WHERE migration_run_id = @migration_run_id
      AND source_schema = @source_schema
      AND source_table = @source_table;
END;
GO