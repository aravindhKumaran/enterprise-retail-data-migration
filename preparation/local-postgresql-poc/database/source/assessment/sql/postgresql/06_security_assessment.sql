
-- SEC-EV-001: DATABASE ROLE INVENTORY

SELECT
    rolname AS role_name,
    rolcanlogin AS can_login,
    rolsuper AS is_superuser,
    rolinherit AS inherits_privileges,
    rolcreatedb AS can_create_database,
    rolcreaterole AS can_create_roles,
    rolreplication AS can_replicate,
    rolbypassrls AS bypasses_row_level_security,
    rolconnlimit AS connection_limit,
    rolvaliduntil AS password_valid_until
FROM pg_roles
WHERE rolname !~ '^pg_'
ORDER BY rolname;


-- SEC-EV-002: ROLE MEMBERSHIP INVENTORY

SELECT
    member_role.rolname AS member_role,
    granted_role.rolname AS granted_role,
    grantor_role.rolname AS grantor_role,
    membership.admin_option
FROM pg_auth_members membership
JOIN pg_roles member_role
    ON membership.member = member_role.oid
JOIN pg_roles granted_role
    ON membership.roleid = granted_role.oid
JOIN pg_roles grantor_role
    ON membership.grantor = grantor_role.oid
WHERE member_role.rolname !~ '^pg_'
  AND granted_role.rolname !~ '^pg_'
ORDER BY
    member_role.rolname,
    granted_role.rolname;



-- SEC-EV-003: SCHEMA PRIVILEGE INVENTORY

SELECT
    n.nspname AS schema_name,
    COALESCE(grantee.rolname, 'PUBLIC') AS grantee,
    privilege.privilege_type,
    privilege.is_grantable
FROM pg_namespace n
CROSS JOIN LATERAL aclexplode(
    COALESCE(
        n.nspacl,
        acldefault('n', n.nspowner)
    )
) AS privilege
LEFT JOIN pg_roles grantee
    ON privilege.grantee = grantee.oid
WHERE n.nspname IN (
    'tpch',
    'retail_ops',
    'dashboard',
    'public'
)
ORDER BY
    n.nspname,
    grantee,
    privilege.privilege_type;


-- SEC-EV-004: TABLE AND VIEW PRIVILEGE INVENTORY

SELECT
    table_schema,
    table_name,
    grantee,
    privilege_type,
    is_grantable
FROM information_schema.role_table_grants
WHERE table_schema IN (
    'tpch',
    'retail_ops',
    'dashboard',
    'public'
)
ORDER BY
    table_schema,
    table_name,
    grantee,
    privilege_type;



-- SEC-EV-005: CURRENT DATABASE CONNECTION SECURITY

SELECT
    a.usename AS connected_user,
    a.datname AS database_name,
    a.client_addr AS client_address,
    s.ssl AS ssl_enabled,
    s.version AS ssl_version,
    s.cipher AS ssl_cipher
FROM pg_stat_activity a
LEFT JOIN pg_stat_ssl s
    ON a.pid = s.pid
WHERE a.pid = pg_backend_pid();
