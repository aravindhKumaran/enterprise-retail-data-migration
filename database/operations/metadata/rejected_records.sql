/*
Purpose:
    Maintain a centralized history of records rejected
    during migration processing.

Responsibilities:
    1. Identify each rejected record uniquely.
    2. Track its migration run and source location.
    3. Preserve the original source record.
    4. Record the reason for rejection.
    5. Maintain rejection timestamps.
*/

CREATE TABLE IF NOT EXISTS retail_ops.rejected_records (
    rejection_id UUID NOT NULL DEFAULT gen_random_uuid(),
    migration_run_id UUID NOT NULL,
    source_table VARCHAR(100) NOT NULL,
    source_file_name VARCHAR(255) NOT NULL,
    source_row_number BIGINT NOT NULL,
    raw_record TEXT NOT NULL,
    rejection_reason TEXT NOT NULL,
    rejected_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_rejected_records
        PRIMARY KEY (rejection_id),

    CONSTRAINT fk_rejected_records_run
        FOREIGN KEY (migration_run_id)
        REFERENCES retail_ops.migration_runs (migration_run_id),

    CONSTRAINT chk_rejected_records_row_number
        CHECK (source_row_number > 0)
);


--ALTER TABLE retail_ops.rejected_records
ADD CONSTRAINT uq_rejected_records_run_table_row
UNIQUE (migration_run_id, source_table, source_row_number);