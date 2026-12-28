SELECT
    pg_describe_object(
        d.classid,
        d.objid,
        d.objsubid
    ) AS dependent_object,

    pg_describe_object(
        d.refclassid,
        d.refobjid,
        d.refobjsubid
    ) AS referenced_object,

    CASE d.deptype
        WHEN 'n' THEN 'NORMAL'
        WHEN 'a' THEN 'AUTO'
        WHEN 'i' THEN 'INTERNAL'
        WHEN 'e' THEN 'EXTENSION'
        ELSE d.deptype::TEXT
    END AS dependency_type

FROM pg_depend d

WHERE
    (
        d.classid = 'pg_class'::regclass
        AND d.objid IN (
            SELECT c.oid
            FROM pg_class c
            JOIN pg_namespace n
                ON n.oid = c.relnamespace
            WHERE n.nspname = 'tpch'
        )
    )
    OR
    (
        d.refclassid = 'pg_class'::regclass
        AND d.refobjid IN (
            SELECT c.oid
            FROM pg_class c
            JOIN pg_namespace n
                ON n.oid = c.relnamespace
            WHERE n.nspname = 'tpch'
        )
    )

ORDER BY
    dependent_object,
    referenced_object;