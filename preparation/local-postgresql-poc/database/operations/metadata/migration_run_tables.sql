/*
Purpose:
    Track the execution status and processing metrics
    of each source table within a migration run.

Responsibilities:
    1. Track individual table processing status.
    2. Record source, staged, valid and rejected row counts.
    3. Record table-level execution timestamps.
    4. Capture table-specific failure details.

Design:
    Each table is tracked once per migration run.
    Overall migration status is maintained separately
    in retail_ops.migration_runs.
*/

CREATE TABLE IF NOT EXISTS retail_ops.migration_run_tables (
    migration_run_id UUID NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',

    source_record_count BIGINT,
    staged_record_count BIGINT NOT NULL DEFAULT 0,
    valid_record_count BIGINT NOT NULL DEFAULT 0,
    rejected_record_count BIGINT NOT NULL DEFAULT 0,

    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_migration_run_tables
        PRIMARY KEY (migration_run_id, table_name),

    CONSTRAINT fk_migration_run_tables_run
        FOREIGN KEY (migration_run_id)
        REFERENCES retail_ops.migration_runs (migration_run_id),

    CONSTRAINT chk_migration_run_tables_status
        CHECK (
            status IN (
                'PENDING',
                'RUNNING',
                'STAGED',
                'VALIDATING',
                'VALIDATED',
                'COMPLETED',
                'FAILED',
                'BLOCKED',
                'CANCELLED'
            )
        ),

    CONSTRAINT chk_migration_run_tables_counts
        CHECK (
            (source_record_count IS NULL OR source_record_count >= 0)
            AND staged_record_count >= 0
            AND valid_record_count >= 0
            AND rejected_record_count >= 0
        ),

    CONSTRAINT chk_migration_run_tables_completion_time
        CHECK (
            completed_at IS NULL
            OR started_at IS NOT NULL
        )
);