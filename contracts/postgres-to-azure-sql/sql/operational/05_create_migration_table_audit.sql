/*
Purpose:
    Track individual table execution details for each
    PostgreSQL-to-Azure-SQL migration run.

Target:
    Azure SQL Database - retail_modernized

Schema:
    retail_ops

Table:
    migration_table_audit

Design:
    One record per table per migration run.
*/

IF OBJECT_ID(
    'retail_ops.migration_table_audit',
    'U'
) IS NULL
BEGIN
    CREATE TABLE retail_ops.migration_table_audit
    (
        -- Unique identifier for each table execution
        table_audit_id UNIQUEIDENTIFIER NOT NULL,

        -- Parent migration execution
        migration_run_id UNIQUEIDENTIFIER NOT NULL,

        -- Table identification
        source_schema VARCHAR(128) NOT NULL,
        source_table VARCHAR(128) NOT NULL,
        target_schema VARCHAR(128) NOT NULL,
        target_table VARCHAR(128) NOT NULL,

        -- Execution lifecycle
        start_time DATETIMEOFFSET(7) NOT NULL,
        end_time DATETIMEOFFSET(7) NULL,

        -- Execution outcome
        status VARCHAR(20) NOT NULL,

        -- Table-level data movement metrics
        rows_read BIGINT NOT NULL
            CONSTRAINT df_migration_table_audit_rows_read
            DEFAULT (0),

        rows_written BIGINT NOT NULL
            CONSTRAINT df_migration_table_audit_rows_written
            DEFAULT (0),

        -- Failure information
        error_code VARCHAR(100) NULL,
        error_message NVARCHAR(MAX) NULL,

        -- Operational timestamps
        created_at DATETIMEOFFSET(7) NOT NULL
            CONSTRAINT df_migration_table_audit_created_at
            DEFAULT (SYSDATETIMEOFFSET()),

        updated_at DATETIMEOFFSET(7) NOT NULL
            CONSTRAINT df_migration_table_audit_updated_at
            DEFAULT (SYSDATETIMEOFFSET()),

        -- Primary key
        CONSTRAINT pk_migration_table_audit
            PRIMARY KEY (table_audit_id),

        -- Parent migration reference
        CONSTRAINT fk_migration_table_audit_migration_runs
            FOREIGN KEY (migration_run_id)
            REFERENCES retail_ops.migration_runs (
                migration_run_id
            ),

        -- One record per table per migration run
        CONSTRAINT uq_migration_table_audit_run_table
            UNIQUE (
                migration_run_id,
                source_schema,
                source_table
            ),

        -- Valid execution statuses
        CONSTRAINT ck_migration_table_audit_status
            CHECK (
                status IN (
                    'PENDING',
                    'RUNNING',
                    'SUCCEEDED',
                    'FAILED',
                    'CANCELLED'
                )
            ),

        -- Execution timestamps must be logically valid
        CONSTRAINT ck_migration_table_audit_execution_time
            CHECK (
                end_time IS NULL
                OR end_time >= start_time
            ),

        -- Row counts cannot be negative
        CONSTRAINT ck_migration_table_audit_row_counts
            CHECK (
                rows_read >= 0
                AND rows_written >= 0
            )
    );

    PRINT 'Table retail_ops.migration_table_audit created successfully.';
END
ELSE
BEGIN
    PRINT 'Table retail_ops.migration_table_audit already exists.';
END;
GO
