
"""
PostgreSQL schema validation module.

Purpose:
    Compare YAML table contracts against the actual PostgreSQL schema
    before data migration begins.

Validation coverage:
    1. Verify that every contracted table exists.
    2. Verify column names and data types.
    3. Verify character lengths.
    4. Verify numeric precision and scale.
    5. Verify nullable and NOT NULL definitions.
    6. Verify primary keys, including composite keys.
    7. Verify foreign keys, including composite relationships.

Design:
    This module validates the physical PostgreSQL schema against
    the logical definitions in the YAML contracts.

    It does not modify the database.

    Individual contract validation and cross-table contract validation
    remain separate responsibilities.
"""

from typing import Any

import psycopg

STAGING_SCHEMA = "retail_ops"

STAGING_METADATA_COLUMNS = {
    "migration_run_id": {
        "data_type": "uuid",
        "nullable": False,
    },
    "source_row_number": {
        "data_type": "bigint",
        "nullable": False,
    },
    "raw_record": {
        "data_type": "text",
        "nullable": False,
    },
    "loaded_at": {
        "data_type": "timestamp with time zone",
        "nullable": False,
    },
}

STAGING_PRIMARY_KEY = [
    "migration_run_id",
    "source_row_number",
]

DATA_TYPE_MAPPING = {
    "integer": "integer",
    "char": "character",
    "varchar": "character varying",
    "numeric": "numeric",
    "date": "date",
}


def get_database_columns(
    connection: psycopg.Connection,
    schema_name: str,
    table_name: str,
) -> dict[str, dict[str, Any]]:
    """Retrieve column metadata from PostgreSQL."""

    query = """
        SELECT
            column_name,
            data_type,
            character_maximum_length,
            numeric_precision,
            numeric_scale,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position;
    """

    rows = connection.execute(
        query,
        (schema_name, table_name),
    ).fetchall()

    return {
        row[0]: {
            "data_type": row[1],
            "length": row[2],
            "precision": row[3],
            "scale": row[4],
            "nullable": row[5] == "YES",
        }
        for row in rows
    }


def get_database_primary_key(
    connection: psycopg.Connection,
    schema_name: str,
    table_name: str,
) -> list[str]:
    """Retrieve primary-key columns in their defined order."""

    query = """
        SELECT attribute.attname
        FROM pg_constraint AS constraint_info
        CROSS JOIN LATERAL
            unnest(constraint_info.conkey)
            WITH ORDINALITY AS key_column(attnum, position)
        JOIN pg_attribute AS attribute
          ON attribute.attrelid = constraint_info.conrelid
         AND attribute.attnum = key_column.attnum
        WHERE constraint_info.contype = 'p'
          AND constraint_info.conrelid =
              to_regclass(%s)
        ORDER BY key_column.position;
    """

    qualified_table = f'"{schema_name}"."{table_name}"'

    rows = connection.execute(
        query,
        (qualified_table,),
    ).fetchall()

    return [row[0] for row in rows]


def get_database_foreign_keys(
    connection: psycopg.Connection,
    schema_name: str,
    table_name: str,
) -> dict[str, dict[str, Any]]:
    """Retrieve foreign-key definitions, preserving column order."""

    query = """
        SELECT
            constraint_info.conname,
            local_attribute.attname,
            referenced_class.relname,
            referenced_attribute.attname,
            local_key.position
        FROM pg_constraint AS constraint_info

        CROSS JOIN LATERAL
            unnest(constraint_info.conkey)
            WITH ORDINALITY AS local_key(attnum, position)

        JOIN LATERAL
            unnest(constraint_info.confkey)
            WITH ORDINALITY AS referenced_key(attnum, position)
          ON referenced_key.position = local_key.position

        JOIN pg_attribute AS local_attribute
          ON local_attribute.attrelid = constraint_info.conrelid
         AND local_attribute.attnum = local_key.attnum

        JOIN pg_class AS referenced_class
          ON referenced_class.oid = constraint_info.confrelid

        JOIN pg_attribute AS referenced_attribute
          ON referenced_attribute.attrelid = constraint_info.confrelid
         AND referenced_attribute.attnum = referenced_key.attnum

        JOIN pg_namespace AS table_namespace
          ON table_namespace.oid = constraint_info.connamespace

        WHERE constraint_info.contype = 'f'
          AND table_namespace.nspname = %s
          AND constraint_info.conrelid = to_regclass(%s)

        ORDER BY constraint_info.conname, local_key.position;
    """

    qualified_table = f'"{schema_name}"."{table_name}"'

    rows = connection.execute(
        query,
        (schema_name, qualified_table),
    ).fetchall()

    foreign_keys: dict[str, dict[str, Any]] = {}

    for row in rows:
        constraint_name = row[0]

        if constraint_name not in foreign_keys:
            foreign_keys[constraint_name] = {
                "columns": [],
                "referenced_table": row[2],
                "referenced_columns": [],
            }

        foreign_keys[constraint_name]["columns"].append(row[1])
        foreign_keys[constraint_name]["referenced_columns"].append(row[3])

    return foreign_keys


def validate_columns(
    table_name: str,
    contract_columns: list[dict[str, Any]],
    database_columns: dict[str, dict[str, Any]],
) -> list[str]:
    """Compare contracted columns against PostgreSQL columns."""

    errors: list[str] = []

    contract_column_names = {
        column["name"] for column in contract_columns
    }

    database_column_names = set(database_columns)

    missing_columns = contract_column_names - database_column_names
    unexpected_columns = database_column_names - contract_column_names

    for column_name in sorted(missing_columns):
        errors.append(
            f"{table_name}: Column '{column_name}' is missing in PostgreSQL."
        )

    for column_name in sorted(unexpected_columns):
        errors.append(
            f"{table_name}: Unexpected PostgreSQL column '{column_name}'."
        )

    for contract_column in contract_columns:
        column_name = contract_column["name"]

        if column_name not in database_columns:
            continue

        actual = database_columns[column_name]

        expected_type = DATA_TYPE_MAPPING.get(
            contract_column["data_type"]
        )

        if expected_type is None:
            errors.append(
                f"{table_name}.{column_name}: "
                f"Unsupported contract data type "
                f"'{contract_column['data_type']}'."
            )
            continue

        if actual["data_type"] != expected_type:
            errors.append(
                f"{table_name}.{column_name}: "
                f"Expected type '{expected_type}', "
                f"found '{actual['data_type']}'."
            )

        if "length" in contract_column:
            if actual["length"] != contract_column["length"]:
                errors.append(
                    f"{table_name}.{column_name}: "
                    f"Expected length {contract_column['length']}, "
                    f"found {actual['length']}."
                )

        if "precision" in contract_column:
            if actual["precision"] != contract_column["precision"]:
                errors.append(
                    f"{table_name}.{column_name}: "
                    f"Expected precision {contract_column['precision']}, "
                    f"found {actual['precision']}."
                )

        if "scale" in contract_column:
            if actual["scale"] != contract_column["scale"]:
                errors.append(
                    f"{table_name}.{column_name}: "
                    f"Expected scale {contract_column['scale']}, "
                    f"found {actual['scale']}."
                )

        expected_nullable = contract_column["nullable"]

        if actual["nullable"] != expected_nullable:
            errors.append(
                f"{table_name}.{column_name}: "
                f"Expected nullable={expected_nullable}, "
                f"found nullable={actual['nullable']}."
            )

    return errors


def validate_staging_columns(
    table_name: str,
    contract_columns: list[dict[str, Any]],
    database_columns: dict[str, dict[str, Any]],
) -> list[str]:
    """Validate staging columns against the contract and metadata rules."""

    errors: list[str] = []

    expected_columns = {
        column["name"]: {
            "data_type": "text",
            "nullable": True,
        }
        for column in contract_columns
    }

    expected_columns.update(STAGING_METADATA_COLUMNS)

    expected_names = set(expected_columns)
    actual_names = set(database_columns)

    missing_columns = expected_names - actual_names
    unexpected_columns = actual_names - expected_names

    for column_name in sorted(missing_columns):
        errors.append(
            f"{table_name}: Staging column '{column_name}' "
            "is missing in PostgreSQL."
        )

    for column_name in sorted(unexpected_columns):
        errors.append(
            f"{table_name}: Unexpected staging column "
            f"'{column_name}'."
        )

    for column_name, expected in expected_columns.items():

        if column_name not in database_columns:
            continue

        actual = database_columns[column_name]

        if actual["data_type"] != expected["data_type"]:
            errors.append(
                f"{table_name}.{column_name}: "
                f"Expected type '{expected['data_type']}', "
                f"found '{actual['data_type']}'."
            )

        if actual["nullable"] != expected["nullable"]:
            errors.append(
                f"{table_name}.{column_name}: "
                f"Expected nullable={expected['nullable']}, "
                f"found nullable={actual['nullable']}."
            )

    return errors


def validate_primary_key(
    table_name: str,
    contract_primary_key: list[str],
    database_primary_key: list[str],
) -> list[str]:
    """Compare contract and PostgreSQL primary keys."""

    if contract_primary_key == database_primary_key:
        return []

    return [
        f"{table_name}: Primary-key mismatch. "
        f"Expected {contract_primary_key}, "
        f"found {database_primary_key}."
    ]


def validate_foreign_keys(
    table_name: str,
    contract_foreign_keys: list[dict[str, Any]],
    database_foreign_keys: dict[str, dict[str, Any]],
) -> list[str]:
    """Compare contract and PostgreSQL foreign keys."""

    errors: list[str] = []

    contract_fk_names = {
        foreign_key["name"]
        for foreign_key in contract_foreign_keys
    }

    database_fk_names = set(database_foreign_keys)

    for foreign_key_name in sorted(
        contract_fk_names - database_fk_names
    ):
        errors.append(
            f"{table_name}: Foreign key '{foreign_key_name}' "
            "is missing in PostgreSQL."
        )

    for foreign_key_name in sorted(
        database_fk_names - contract_fk_names
    ):
        errors.append(
            f"{table_name}: Unexpected PostgreSQL foreign key "
            f"'{foreign_key_name}'."
        )

    for contract_fk in contract_foreign_keys:
        foreign_key_name = contract_fk["name"]

        if foreign_key_name not in database_foreign_keys:
            continue

        actual = database_foreign_keys[foreign_key_name]
        expected_reference = contract_fk["references"]

        if actual["columns"] != contract_fk["columns"]:
            errors.append(
                f"{table_name}.{foreign_key_name}: "
                f"Local column mismatch. "
                f"Expected {contract_fk['columns']}, "
                f"found {actual['columns']}."
            )

        if actual["referenced_table"] != expected_reference["table"]:
            errors.append(
                f"{table_name}.{foreign_key_name}: "
                f"Referenced table mismatch. "
                f"Expected '{expected_reference['table']}', "
                f"found '{actual['referenced_table']}'."
            )

        if (
            actual["referenced_columns"]
            != expected_reference["columns"]
        ):
            errors.append(
                f"{table_name}.{foreign_key_name}: "
                f"Referenced column mismatch. "
                f"Expected {expected_reference['columns']}, "
                f"found {actual['referenced_columns']}."
            )

    return errors


def validate_database_schema(
    contracts: dict[str, dict[str, Any]],
    connection: psycopg.Connection,
) -> bool:
    """Validate all table contracts against the PostgreSQL schema."""

    print("\nStarting PostgreSQL schema validation...")

    all_errors: list[str] = []

    for table_name, contract in contracts.items():
        table_definition = contract["table"]

        target = table_definition["target"]

        schema_name = target["schema"]
        target_table = target["table"]

        print(f"\nValidating PostgreSQL table: {schema_name}.{target_table}")

        # Verify table existence.
        table_exists = connection.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = %s
                  AND table_name = %s
                  AND table_type = 'BASE TABLE'
            );
            """,
            (schema_name, target_table),
        ).fetchone()[0]

        if not table_exists:
            all_errors.append(
                f"{schema_name}.{target_table}: "
                "Table does not exist in PostgreSQL."
            )
            print("FAIL: Table does not exist.")
            continue

        table_errors: list[str] = []

        database_columns = get_database_columns(
            connection,
            schema_name,
            target_table,
        )

        database_primary_key = get_database_primary_key(
            connection,
            schema_name,
            target_table,
        )

        database_foreign_keys = get_database_foreign_keys(
            connection,
            schema_name,
            target_table,
        )

        table_errors.extend(
            validate_columns(
                target_table,
                table_definition["columns"],
                database_columns,
            )
        )

        table_errors.extend(
            validate_primary_key(
                target_table,
                table_definition["primary_key"],
                database_primary_key,
            )
        )

        table_errors.extend(
            validate_foreign_keys(
                target_table,
                table_definition["foreign_keys"],
                database_foreign_keys,
            )
        )

        if table_errors:
            all_errors.extend(table_errors)

            for error in table_errors:
                print(f"FAIL: {error}")
        else:
            print("PASS: PostgreSQL schema matches contract.")

    print("\nPOSTGRESQL SCHEMA VALIDATION SUMMARY")
    print("------------------------------------")
    print(f"Tables checked: {len(contracts)}")
    print(f"Validation errors: {len(all_errors)}")

    if all_errors:
        print("\nRESULT: SCHEMA VALIDATION FAILED")
        return False

    print("\nRESULT: ALL POSTGRESQL SCHEMAS MATCH CONTRACTS")
    return True



def validate_staging_table_schema(
    contract: dict[str, Any],
    connection: psycopg.Connection,
) -> bool:
    """Validate a raw staging table against its source contract."""

    table_definition = contract["table"]
    target = table_definition["target"]

    target_table = target["table"]
    staging_table = f"{target_table}_stage"
    schema_name = STAGING_SCHEMA

    print(
        f"\nValidating staging table: "
        f"{schema_name}.{staging_table}"
    )

    # Verify staging table existence.
    table_exists = connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_name = %s
              AND table_type = 'BASE TABLE'
        );
        """,
        (schema_name, staging_table),
    ).fetchone()[0]

    if not table_exists:
        print("FAIL: Staging table does not exist.")
        return False

    errors: list[str] = []

    # Retrieve actual PostgreSQL metadata.
    database_columns = get_database_columns(
        connection,
        schema_name,
        staging_table,
    )

    database_primary_key = get_database_primary_key(
        connection,
        schema_name,
        staging_table,
    )

    database_foreign_keys = get_database_foreign_keys(
        connection,
        schema_name,
        staging_table,
    )

    # Validate columns.
    errors.extend(
        validate_staging_columns(
            staging_table,
            table_definition["columns"],
            database_columns,
        )
    )

    # Validate primary key.
    errors.extend(
        validate_primary_key(
            staging_table,
            STAGING_PRIMARY_KEY,
            database_primary_key,
        )
    )

    # Staging tables must not have foreign keys.
    if database_foreign_keys:
        errors.append(
            f"{staging_table}: Unexpected foreign keys found: "
            f"{sorted(database_foreign_keys)}."
        )

    if errors:
        for error in errors:
            print(f"FAIL: {error}")

        return False

    print("PASS: Staging table schema matches expected structure.")

    return True
