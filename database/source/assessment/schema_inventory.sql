SELECT
    n.nspname AS schema_name,
    r.rolname AS schema_owner
FROM pg_namespace n
JOIN pg_roles r
    ON r.oid = n.nspowner
WHERE n.nspname NOT IN ('information_schema')
  AND n.nspname NOT LIKE 'pg_%'
ORDER BY n.nspname;


SELECT
    grantee,
    schema_name,
    privilege_type,
    is_grantable
FROM information_schema.schema_privileges
WHERE schema_name IN ('tpch', 'retail_ops')
ORDER BY schema_name, grantee, privilege_type;