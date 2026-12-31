/*
Purpose:
    Create a stored procedure to finalize an overall
    migration execution.

Procedure:
    retail_ops.usp_complete_migration_run

Behavior:
    - Updates execution end timestamp.
    - Updates overall migration status.
    - Records aggregate row counts.
    - Captures overall error details.
*/

CREATE OR ALTER PROCEDURE retail_ops.usp_complete_migration_run
(
    @migration_run_id UNIQUEIDENTIFIER,
    @status VARCHAR(20),
    @total_rows_read BIGINT,
    @total_rows_written BIGINT,
    @error_code VARCHAR(100) = NULL,
    @error_message NVARCHAR(MAX) = NULL
)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @migration_run_id IS NULL
        THROW 50011, 'Migration run ID cannot be NULL.', 1;

    IF @status NOT IN (
        'SUCCEEDED',
        'FAILED',
        'PARTIALLY_SUCCEEDED',
        'CANCELLED'
    )
        THROW 50012, 'Invalid final migration status.', 1;

    IF @total_rows_read IS NULL OR @total_rows_read < 0
        THROW 50013, 'Total rows read cannot be NULL or negative.', 1;

    IF @total_rows_written IS NULL OR @total_rows_written < 0
        THROW 50014, 'Total rows written cannot be NULL or negative.', 1;

    UPDATE retail_ops.migration_runs
    SET
        end_time = SYSDATETIMEOFFSET(),
        status = @status,
        total_rows_read = @total_rows_read,
        total_rows_written = @total_rows_written,
        error_code = @error_code,
        error_message = @error_message,
        updated_at = SYSDATETIMEOFFSET()
    WHERE migration_run_id = @migration_run_id
      AND status = 'RUNNING';

    IF @@ROWCOUNT = 0
        THROW 50015,
            'Migration run does not exist or is not currently RUNNING.',
            1;

    SELECT
        migration_run_id,
        status,
        start_time,
        end_time,
        total_rows_read,
        total_rows_written
    FROM retail_ops.migration_runs
    WHERE migration_run_id = @migration_run_id;
END;
GO
