/*
Purpose:
    Track the lifecycle and execution summary of each
    PostgreSQL-to-Azure-SQL migration run.

Target:
    Azure SQL Database - retail_modernized

Schema:
    retail_ops

Table:
    migration_runs

Design:
    One record per overall migration execution.
*/

IF OBJECT_ID(
    'retail_ops.migration_runs',
    'U'
) IS NULL
BEGIN
    CREATE TABLE retail_ops.migration_runs
    (
        -- Unique identifier for each migration execution
        migration_run_id UNIQUEIDENTIFIER NOT NULL,

        -- Migration identification
        migration_name VARCHAR(200) NOT NULL,
        migration_type VARCHAR(30) NOT NULL,

        -- Source and target identification
        source_system VARCHAR(100) NOT NULL,
        source_database VARCHAR(128) NOT NULL,
        target_system VARCHAR(100) NOT NULL,
        target_database VARCHAR(128) NOT NULL,

        -- Execution lifecycle
        start_time DATETIMEOFFSET(7) NOT NULL,
        end_time DATETIMEOFFSET(7) NULL,

        -- Execution outcome
        status VARCHAR(20) NOT NULL,

        -- Aggregate execution metrics
        total_rows_read BIGINT NOT NULL
            CONSTRAINT df_migration_runs_total_rows_read
            DEFAULT (0),

        total_rows_written BIGINT NOT NULL
            CONSTRAINT df_migration_runs_total_rows_written
            DEFAULT (0),

        -- Failure information
        error_code VARCHAR(100) NULL,
        error_message NVARCHAR(MAX) NULL,

        -- Operational timestamps
        created_at DATETIMEOFFSET(7) NOT NULL
            CONSTRAINT df_migration_runs_created_at
            DEFAULT (SYSDATETIMEOFFSET()),

        updated_at DATETIMEOFFSET(7) NOT NULL
            CONSTRAINT df_migration_runs_updated_at
            DEFAULT (SYSDATETIMEOFFSET()),

        -- Primary key
        CONSTRAINT pk_migration_runs
            PRIMARY KEY (migration_run_id),

        -- Valid migration execution types
        CONSTRAINT ck_migration_runs_migration_type
            CHECK (
                migration_type IN (
                    'FULL',
                    'INCREMENTAL',
                    'CDC'
                )
            ),

        -- Valid execution statuses
        CONSTRAINT ck_migration_runs_status
            CHECK (
                status IN (
                    'PENDING',
                    'RUNNING',
                    'SUCCEEDED',
                    'FAILED',
                    'PARTIALLY_SUCCEEDED',
                    'CANCELLED'
                )
            ),

        -- Execution timestamps must be logically valid
        CONSTRAINT ck_migration_runs_execution_time
            CHECK (
                end_time IS NULL
                OR end_time >= start_time
            ),

        -- Row counts cannot be negative
        CONSTRAINT ck_migration_runs_row_counts
            CHECK (
                total_rows_read >= 0
                AND total_rows_written >= 0
            )
    );

    PRINT 'Table retail_ops.migration_runs created successfully.';
END
ELSE
BEGIN
    PRINT 'Table retail_ops.migration_runs already exists.';
END;
GO
