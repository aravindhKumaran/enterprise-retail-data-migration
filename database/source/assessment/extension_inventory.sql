SELECT
    e.extname AS extension_name,
    e.extversion AS installed_version,
    n.nspname AS extension_schema,
    a.default_version,
    a.comment AS description
FROM pg_extension e
JOIN pg_namespace n
    ON n.oid = e.extnamespace
LEFT JOIN pg_available_extensions a
    ON a.name = e.extname
ORDER BY e.extname;


SELECT
    name AS extension_name,
    default_version,
    comment AS description
FROM pg_available_extensions
WHERE installed_version IS NULL
ORDER BY name;