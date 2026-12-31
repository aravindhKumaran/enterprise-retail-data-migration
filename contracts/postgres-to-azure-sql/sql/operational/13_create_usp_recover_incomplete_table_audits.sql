
CREATE OR ALTER PROCEDURE retail_ops.usp_recover_incomplete_table_audits
(
    @migration_run_id UNIQUEIDENTIFIER
)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @recovered_count INT;

    IF @migration_run_id IS NULL
    BEGIN
        THROW 51000, 'Migration run ID cannot be NULL.', 1;
    END;

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS
        (
            SELECT 1
            FROM retail_ops.migration_runs WITH (UPDLOCK, HOLDLOCK)
            WHERE migration_run_id = @migration_run_id
              AND status = 'RUNNING'
        )
        BEGIN
            THROW 51001,
                'Migration run does not exist or is not RUNNING.',
                1;
        END;

        UPDATE retail_ops.migration_table_audit
        SET
            status = 'FAILED',
            end_time = SYSDATETIMEOFFSET(),
            error_code = 'TABLE_AUDIT_RECOVERY_REQUIRED',
            error_message =
                'The table migration pipeline terminated before its audit could be completed. Recovery marked this audit as FAILED.',
            updated_at = SYSDATETIMEOFFSET()
        WHERE migration_run_id = @migration_run_id
          AND status = 'RUNNING';

        SET @recovered_count = @@ROWCOUNT;

        COMMIT TRANSACTION;

        SELECT
            @migration_run_id AS migration_run_id,
            @recovered_count AS recovered_audit_count;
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
