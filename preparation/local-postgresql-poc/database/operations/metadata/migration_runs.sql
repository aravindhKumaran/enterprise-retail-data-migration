/*
Purpose:
    Maintain one record for each migration execution.

Responsibilities:
    1. Assign a unique ID to every migration run.
    2. Track overall migration status.
    3. Record start and completion timestamps.
    4. Capture overall failure details.

Design:
    Individual table execution details will be maintained
    separately in retail_ops.migration_run_tables.
*/

CREATE TABLE IF NOT EXISTS retail_ops.migration_runs (
    migration_run_id UUID NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_migration_runs
        PRIMARY KEY (migration_run_id),

    CONSTRAINT chk_migration_runs_status
        CHECK (
            status IN (
                'PENDING',
                'RUNNING',
                'COMPLETED',
                'FAILED',
                'BLOCKED',
                'CANCELLED'
            )
        ),

    CONSTRAINT chk_migration_runs_completion_time
        CHECK (
            completed_at IS NULL
            OR started_at IS NOT NULL
        )
);