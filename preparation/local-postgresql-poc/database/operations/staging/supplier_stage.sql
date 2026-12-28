/*
Purpose:
    Store raw supplier records for each migration run.

Responsibilities:
    1. Preserve source values as TEXT.
    2. Track the migration run and original source row.
    3. Preserve the original source record.
    4. Record when each row was staged.

Design:
    Raw staging is independent of target-table constraints.
    Data validation and type conversion happen later.
*/

CREATE TABLE IF NOT EXISTS retail_ops.supplier_stage (
    migration_run_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,
    s_suppkey TEXT,
    s_name TEXT,
    s_address TEXT,
    s_nationkey TEXT,
    s_phone TEXT,
    s_acctbal TEXT,
    s_comment TEXT,
    raw_record TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_supplier_stage
        PRIMARY KEY (migration_run_id, source_row_number)
);