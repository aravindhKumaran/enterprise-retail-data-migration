SELECT
    rolname AS role_name,
    rolsuper AS is_superuser,
    rolinherit AS inherit_privileges,
    rolcreaterole AS can_create_roles,
    rolcreatedb AS can_create_databases,
    rolcanlogin AS can_login,
    rolreplication AS can_replicate
FROM pg_roles
WHERE rolname !~ '^pg_'
ORDER BY rolname;


SELECT
    grantee,
    table_schema,
    table_name,
    privilege_type,
    is_grantable
FROM information_schema.role_table_grants
WHERE table_schema = 'tpch'
ORDER BY
    table_name,
    grantee,
    privilege_type;