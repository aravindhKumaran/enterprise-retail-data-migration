CREATE OR ALTER PROCEDURE retail_ops.usp_finalize_migration_run
(
    @migration_run_id UNIQUEIDENTIFIER
)
AS
BEGIN
	SET
	NOCOUNT ON;
	
	SET
	XACT_ABORT ON;
	
	DECLARE
        @parent_status VARCHAR(20),
	@total_table_count BIGINT,
	@succeeded_count BIGINT,
	@failed_count BIGINT,
	@cancelled_count BIGINT,
	@running_count BIGINT,
	@total_rows_read BIGINT,
	@total_rows_written BIGINT,
	@final_status VARCHAR(20),
	@error_code VARCHAR(100),
	@error_message NVARCHAR(MAX);
BEGIN
	TRY
BEGIN
		TRANSACTION;
-- Validate migration run ID.
        IF @migration_run_id IS NULL
BEGIN
	THROW 50041,
	'Migration run ID cannot be NULL.',
	1;
END;
-- Lock and validate the parent migration record.
        SELECT
	@parent_status = status
FROM
	retail_ops.migration_runs WITH (UPDLOCK,
	HOLDLOCK)
WHERE
	migration_run_id = @migration_run_id;

IF @parent_status IS NULL
OR @parent_status <> 'RUNNING'
        BEGIN
            THROW 50042,
'Migration run does not exist or is not currently RUNNING.',
1;
END;
-- Aggregate and lock the child table audit records.
        SELECT
	@total_table_count = COUNT_BIG(*),
	@succeeded_count = COALESCE(SUM(
                CASE WHEN status = 'SUCCEEDED'
                    THEN CONVERT(BIGINT, 1)
                    ELSE CONVERT(BIGINT, 0)
                END
            ), 0),
	@failed_count = COALESCE(SUM(
                CASE WHEN status = 'FAILED'
                    THEN CONVERT(BIGINT, 1)
                    ELSE CONVERT(BIGINT, 0)
                END
            ), 0),
	@cancelled_count = COALESCE(SUM(
                CASE WHEN status = 'CANCELLED'
                    THEN CONVERT(BIGINT, 1)
                    ELSE CONVERT(BIGINT, 0)
                END
            ), 0),
	@running_count = COALESCE(SUM(
                CASE WHEN status = 'RUNNING'
                    THEN CONVERT(BIGINT, 1)
                    ELSE CONVERT(BIGINT, 0)
                END
            ), 0),
	@total_rows_read = COALESCE(SUM(rows_read), 0),
	@total_rows_written = COALESCE(SUM(rows_written), 0)
FROM
	retail_ops.migration_table_audit WITH (UPDLOCK,
	HOLDLOCK)
WHERE
	migration_run_id = @migration_run_id;
-- Ensure table audit records exist.
        IF @total_table_count = 0
        BEGIN
            THROW 50043,
'No table audit records found for this migration run.',
1;
END;
-- Do not finalize while table migrations are still running.
        IF @running_count > 0
        BEGIN
            THROW 50044,
'Cannot finalize migration while table audits are still RUNNING.',
1;
END;
-- Determine the overall migration status.
        IF @succeeded_count = @total_table_count
        BEGIN
            SET
@final_status = 'SUCCEEDED';
END
ELSE
        BEGIN
            IF @succeeded_count > 0
            BEGIN
                SET
@final_status = 'PARTIALLY_SUCCEEDED';
END
ELSE
            BEGIN
                IF @failed_count > 0
                BEGIN
                    SET
@final_status = 'FAILED';
END
ELSE
                BEGIN
                    SET
@final_status = 'CANCELLED';
END;
END;
END;
-- Populate overall error information.
        IF @final_status = 'SUCCEEDED'
        BEGIN
            SET
@error_code = NULL;

SET
@error_message = NULL;
END
ELSE
        BEGIN
            SET
@error_code = 'TABLE_MIGRATION_NOT_FULLY_SUCCEEDED';

SET
@error_message =
                'One or more table migrations did not succeed. Review retail_ops.migration_table_audit for table-level details.';
END;
-- Complete the parent migration record.
        EXEC retail_ops.usp_complete_migration_run
            @migration_run_id = @migration_run_id,
            @status = @final_status,
            @total_rows_read = @total_rows_read,
            @total_rows_written = @total_rows_written,
            @error_code = @error_code,
            @error_message = @error_message;

COMMIT TRANSACTION;
END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
        BEGIN
            ROLLBACK TRANSACTION;
END;

THROW;
END CATCH;
END;
GO