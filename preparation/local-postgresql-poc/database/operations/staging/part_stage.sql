/*
Purpose:
    Store raw part records for each migration run.

Responsibilities:
    1. Preserve source values as TEXT.
    2. Track the migration run and original source row.
    3. Preserve the original source record.
    4. Record when each row was staged.

Design:
    Raw staging is independent of target-table constraints.
    Data validation and type conversion happen later.
*/

CREATE TABLE IF NOT EXISTS retail_ops.part_stage (
    migration_run_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,
    p_partkey TEXT,
    p_name TEXT,
    p_mfgr TEXT,
    p_brand TEXT,
    p_type TEXT,
    p_size TEXT,
    p_container TEXT,
    p_retailprice TEXT,
    p_comment TEXT,
    raw_record TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_part_stage
        PRIMARY KEY (migration_run_id, source_row_number)
);