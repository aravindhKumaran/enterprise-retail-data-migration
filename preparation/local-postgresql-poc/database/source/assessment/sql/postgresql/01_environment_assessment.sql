-- Assessment: PostgreSQL database environment
-- Evidence ID: ENV-EV-001
-- Purpose: Capture database identity, version, encoding,
--          collation, character classification and timezone.

SELECT
    current_database() AS database_name,
    current_user AS connected_user,
    version() AS postgres_version,
    current_setting('server_encoding') AS server_encoding,
    d.datcollate AS collation,
    d.datctype AS character_classification,
    current_setting('TimeZone') AS timezone,
    pg_postmaster_start_time() AS server_start_time
FROM pg_database d
WHERE d.datname = current_database();