/*
Purpose:
    Store raw orders records for each migration run.

Responsibilities:
    1. Preserve source values as TEXT.
    2. Track the migration run and original source row.
    3. Preserve the original source record.
    4. Record when each row was staged.

Design:
    Raw staging is independent of target-table constraints.
    Data validation and type conversion happen later.
*/

CREATE TABLE IF NOT EXISTS retail_ops.orders_stage (
    migration_run_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,
    o_orderkey TEXT,
    o_custkey TEXT,
    o_orderstatus TEXT,
    o_totalprice TEXT,
    o_orderdate TEXT,
    o_orderpriority TEXT,
    o_clerk TEXT,
    o_shippriority TEXT,
    o_comment TEXT,
    raw_record TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_orders_stage
        PRIMARY KEY (migration_run_id, source_row_number)
);