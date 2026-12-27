/*
Purpose:
    Store raw lineitem records for each migration run.

Responsibilities:
    1. Preserve source values as TEXT.
    2. Track the migration run and original source row.
    3. Preserve the original source record.
    4. Record when each row was staged.

Design:
    Raw staging is independent of target-table constraints.
    Data validation and type conversion happen later.
*/

CREATE TABLE IF NOT EXISTS retail_ops.lineitem_stage (
    migration_run_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,
    l_orderkey TEXT,
    l_partkey TEXT,
    l_suppkey TEXT,
    l_linenumber TEXT,
    l_quantity TEXT,
    l_extendedprice TEXT,
    l_discount TEXT,
    l_tax TEXT,
    l_returnflag TEXT,
    l_linestatus TEXT,
    l_shipdate TEXT,
    l_commitdate TEXT,
    l_receiptdate TEXT,
    l_shipinstruct TEXT,
    l_shipmode TEXT,
    l_comment TEXT,
    raw_record TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_lineitem_stage
        PRIMARY KEY (migration_run_id, source_row_number)
);