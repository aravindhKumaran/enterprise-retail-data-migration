SELECT
    current_database() AS database_name,
    current_user AS connected_user,
    version() AS postgres_version,
    pg_encoding_to_char(encoding) AS encoding,
    datcollate AS collation,
    datctype AS character_classification
FROM pg_database
WHERE datname = current_database();


SELECT
    name,
    setting,
    unit,
    source,
    pending_restart
FROM pg_settings
WHERE name IN (
    'max_connections',
    'shared_buffers',
    'work_mem',
    'maintenance_work_mem',
    'effective_cache_size',
    'max_wal_size',
    'min_wal_size',
    'wal_level',
    'archive_mode',
    'max_wal_senders',
    'max_replication_slots',
    'checkpoint_timeout'
)
ORDER BY name;