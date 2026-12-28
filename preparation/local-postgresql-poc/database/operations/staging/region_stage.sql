CREATE TABLE IF NOT EXISTS retail_ops.region_stage (
    migration_run_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    r_regionkey TEXT,
    r_name TEXT,
    r_comment TEXT,

    raw_record TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_region_stage
        PRIMARY KEY (migration_run_id, source_row_number)
);