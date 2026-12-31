
from pathlib import Path
import re
import sys

import yaml


# ---------------------------------------------------------------------
# PATHS AND CONFIGURATION
# ---------------------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[3]

CONTRACTS_DIR = Path(__file__).resolve().parents[1]
TABLES_DIR = CONTRACTS_DIR / "tables"

OUTPUT_DIR = CONTRACTS_DIR / "sql" / "generated"

VALIDATOR_PATH = CONTRACTS_DIR / "validate_contracts.py"

EXPECTED_FILES = [
    "customer.yaml",
    "orders.yaml",
    "lineitem.yaml",
    "nation.yaml",
    "part.yaml",
    "partsupp.yaml",
    "region.yaml",
    "supplier.yaml",
]

TARGET_DATABASE = "retail_modernized"
TARGET_SCHEMA = "retail"


# ---------------------------------------------------------------------
# SQL IDENTIFIER HANDLING
# ---------------------------------------------------------------------

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def quote_identifier(identifier):
    """
    Validate and quote a SQL Server identifier.
    """

    if not isinstance(identifier, str):
        raise ValueError("SQL identifier must be a string.")

    if not IDENTIFIER_PATTERN.fullmatch(identifier):
        raise ValueError(
            f"Invalid SQL identifier: {identifier!r}"
        )

    return f"[{identifier}]"


def qualified_table(schema, table):
    return (
        f"{quote_identifier(schema)}."
        f"{quote_identifier(table)}"
    )


# ---------------------------------------------------------------------
# YAML CONTRACT LOADING
# ---------------------------------------------------------------------

def load_contracts():
    contracts = {}

    for filename in EXPECTED_FILES:
        file_path = TABLES_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Missing contract file: {file_path}"
            )

        with file_path.open(
            "r",
            encoding="utf-8-sig",
        ) as file:
            contract = yaml.safe_load(file)

        if not isinstance(contract, dict):
            raise ValueError(
                f"{filename}: contract root must be a mapping."
            )

        metadata = contract.get("contract", {})
        table_name = metadata.get("name")

        if not table_name:
            raise ValueError(
                f"{filename}: missing contract.name."
            )

        if table_name != Path(filename).stem:
            raise ValueError(
                f"{filename}: contract name does not match filename."
            )

        if table_name in contracts:
            raise ValueError(
                f"Duplicate contract for table: {table_name}"
            )

        source = contract.get("source", {})
        target = contract.get("target", {})

        if source.get("database") != "retail_legacy":
            raise ValueError(
                f"{filename}: unexpected source database."
            )

        if source.get("schema") != "tpch":
            raise ValueError(
                f"{filename}: unexpected source schema."
            )

        if target.get("database") != TARGET_DATABASE:
            raise ValueError(
                f"{filename}: unexpected target database."
            )

        if target.get("schema") != TARGET_SCHEMA:
            raise ValueError(
                f"{filename}: unexpected target schema."
            )

        if target.get("table") != table_name:
            raise ValueError(
                f"{filename}: target table name mismatch."
            )

        contracts[table_name] = contract

    return contracts


# ---------------------------------------------------------------------
# DEPENDENCY ORDERING
# ---------------------------------------------------------------------

def get_table_creation_order(contracts):
    """
    Return tables in foreign-key dependency order.

    Referenced tables are created before dependent tables.
    """

    dependencies = {
        table_name: set()
        for table_name in contracts
    }

    for table_name, contract in contracts.items():
        foreign_keys = contract["constraints"].get(
            "foreign_keys",
            [],
        )

        for foreign_key in foreign_keys:
            referenced_table = foreign_key["references"]["table"]

            if referenced_table not in contracts:
                raise ValueError(
                    f"{table_name}: referenced table "
                    f"'{referenced_table}' has no contract."
                )

            dependencies[table_name].add(referenced_table)

    ordered_tables = []
    remaining = {
        table: set(deps)
        for table, deps in dependencies.items()
    }

    while remaining:
        ready_tables = sorted(
            table
            for table, deps in remaining.items()
            if not deps
        )

        if not ready_tables:
            raise ValueError(
                "Circular foreign-key dependency detected: "
                + ", ".join(sorted(remaining))
            )

        for table in ready_tables:
            ordered_tables.append(table)
            del remaining[table]

        for deps in remaining.values():
            deps.difference_update(ready_tables)

    return ordered_tables


# ---------------------------------------------------------------------
# TARGET DATA TYPE GENERATION
# ---------------------------------------------------------------------

def generate_sql_type(column):
    """
    Convert target_type and its parameters into SQL Server types.
    """

    target_type = column["target_type"].lower()

    if target_type in {"varchar", "nvarchar", "char", "nchar"}:
        length = column.get("target_length")

        if not isinstance(length, int) or length <= 0:
            raise ValueError(
                f"Column '{column['name']}': "
                f"valid target_length required for {target_type}."
            )

        return f"{target_type.upper()}({length})"

    if target_type in {"decimal", "numeric"}:
        precision = column.get("target_precision")
        scale = column.get("target_scale")

        if not isinstance(precision, int) or not isinstance(scale, int):
            raise ValueError(
                f"Column '{column['name']}': "
                "target_precision and target_scale are required."
            )

        if not 1 <= precision <= 38:
            raise ValueError(
                f"Column '{column['name']}': "
                "SQL Server decimal precision must be between 1 and 38."
            )

        if not 0 <= scale <= precision:
            raise ValueError(
                f"Column '{column['name']}': "
                "decimal scale must be between 0 and precision."
            )

        return f"{target_type.upper()}({precision},{scale})"

    if target_type == "datetimeoffset":
        precision = column.get("target_precision", 7)

        if not isinstance(precision, int) or not 0 <= precision <= 7:
            raise ValueError(
                f"Column '{column['name']}': "
                "datetimeoffset precision must be between 0 and 7."
            )

        return f"DATETIMEOFFSET({precision})"

    simple_types = {
        "int": "INT",
        "bigint": "BIGINT",
        "smallint": "SMALLINT",
        "tinyint": "TINYINT",
        "bit": "BIT",
        "date": "DATE",
        "datetime2": "DATETIME2",
        "uniqueidentifier": "UNIQUEIDENTIFIER",
        "float": "FLOAT",
        "real": "REAL",
    }

    if target_type not in simple_types:
        raise ValueError(
            f"Unsupported target SQL type '{target_type}' "
            f"for column '{column['name']}'."
        )

    return simple_types[target_type]


# ---------------------------------------------------------------------
# SCHEMA SCRIPT
# ---------------------------------------------------------------------

def generate_schema_script():
    return f"""/*
===============================================================================
RETAIL DATA PLATFORM MODERNIZATION
Target schema creation
Target database: {TARGET_DATABASE}
===============================================================================
*/

IF SCHEMA_ID(N'{TARGET_SCHEMA}') IS NULL
BEGIN
    EXEC(N'CREATE SCHEMA {quote_identifier(TARGET_SCHEMA)}');
END;
GO
"""


# ---------------------------------------------------------------------
# TABLE SCRIPT
# ---------------------------------------------------------------------

def generate_table_script(contracts, table_order):
    statements = [
        "/*",
        "===============================================================================",
        "RETAIL DATA PLATFORM MODERNIZATION",
        "Azure SQL table creation",
        f"Target database: {TARGET_DATABASE}",
        f"Target schema: {TARGET_SCHEMA}",
        "Generated from YAML migration contracts",
        "===============================================================================",
        "*/",
        "",
    ]

    for table_name in table_order:
        contract = contracts[table_name]

        statements.append(
            f"-- Table: {TARGET_SCHEMA}.{table_name}"
        )

        statements.append(
            f"CREATE TABLE {qualified_table(TARGET_SCHEMA, table_name)}"
        )

        statements.append("(")

        column_definitions = []

        for column in contract["columns"]:
            column_name = quote_identifier(column["name"])
            sql_type = generate_sql_type(column)

            nullable = (
                "NULL"
                if column["target_nullable"]
                else "NOT NULL"
            )

            column_definitions.append(
                f"    {column_name} {sql_type} {nullable}"
            )

        statements.append(",\n".join(column_definitions))
        statements.append(");")
        statements.append("GO")
        statements.append("")

    return "\n".join(statements)


# ---------------------------------------------------------------------
# CONSTRAINT SCRIPT
# ---------------------------------------------------------------------

def generate_constraint_script(contracts, table_order):
    statements = [
        "/*",
        "===============================================================================",
        "RETAIL DATA PLATFORM MODERNIZATION",
        "Azure SQL constraints",
        f"Target database: {TARGET_DATABASE}",
        f"Target schema: {TARGET_SCHEMA}",
        "===============================================================================",
        "*/",
        "",
    ]

    # Primary keys are created before foreign keys.

    for table_name in table_order:
        contract = contracts[table_name]
        primary_key = contract["constraints"]["primary_key"]

        constraint_name = quote_identifier(primary_key["name"])

        columns = ", ".join(
            quote_identifier(column)
            for column in primary_key["columns"]
        )

        statements.append(
            f"ALTER TABLE {qualified_table(TARGET_SCHEMA, table_name)}"
        )

        statements.append(
            f"ADD CONSTRAINT {constraint_name} "
            f"PRIMARY KEY ({columns});"
        )

        statements.append("GO")
        statements.append("")

    # Default constraints.

    for table_name in table_order:
        contract = contracts[table_name]

        for default in contract.get("defaults", []):
            column_name = default["column"]
            value = default["value"]

            if isinstance(value, bool):
                sql_value = "1" if value else "0"
            elif isinstance(value, (int, float)):
                sql_value = str(value)
            elif isinstance(value, str):
                escaped_value = value.replace("'", "''")
                sql_value = f"N'{escaped_value}'"
            else:
                raise ValueError(
                    f"Unsupported default value for "
                    f"{table_name}.{column_name}."
                )

            constraint_name = quote_identifier(
                f"df_{table_name}_{column_name}"
            )

            statements.append(
                f"ALTER TABLE {qualified_table(TARGET_SCHEMA, table_name)}"
            )

            statements.append(
                f"ADD CONSTRAINT {constraint_name} "
                f"DEFAULT {sql_value} "
                f"FOR {quote_identifier(column_name)};"
            )

            statements.append("GO")
            statements.append("")

    # Foreign keys are created after all tables and primary keys exist.

    for table_name in table_order:
        contract = contracts[table_name]

        for foreign_key in contract["constraints"].get(
            "foreign_keys",
            [],
        ):
            constraint_name = quote_identifier(
                foreign_key["name"]
            )

            source_columns = ", ".join(
                quote_identifier(column)
                for column in foreign_key["columns"]
            )

            reference = foreign_key["references"]

            referenced_table = qualified_table(
                reference["schema"],
                reference["table"],
            )

            referenced_columns = ", ".join(
                quote_identifier(column)
                for column in reference["columns"]
            )

            statements.append(
                f"ALTER TABLE {qualified_table(TARGET_SCHEMA, table_name)}"
            )

            statements.append(
                f"ADD CONSTRAINT {constraint_name} "
                f"FOREIGN KEY ({source_columns}) "
                f"REFERENCES {referenced_table} "
                f"({referenced_columns});"
            )

            statements.append("GO")
            statements.append("")

    return "\n".join(statements)


# ---------------------------------------------------------------------
# OUTPUT GENERATION
# ---------------------------------------------------------------------

def write_output(filename, content):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / filename

    output_path.write_text(
        content.rstrip() + "\n",
        encoding="utf-8",
    )

    print(f"[GENERATED] {output_path}")


# ---------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------

def main():
    print("=" * 75)
    print("POSTGRESQL TO AZURE SQL - DDL GENERATOR")
    print("=" * 75)

    # Validate contracts before generating SQL.

    if not VALIDATOR_PATH.exists():
        print(
            f"[FAIL] Contract validator not found: {VALIDATOR_PATH}"
        )
        return 1

    import subprocess

    result = subprocess.run(
        [sys.executable, str(VALIDATOR_PATH)],
        check=False,
    )

    if result.returncode != 0:
        print(
            "[FAIL] Contract validation failed. "
            "DDL generation cancelled."
        )
        return 1

    print("[PASS] Contract validation completed.")
    print()

    try:
        contracts = load_contracts()

        print(
            f"[PASS] Loaded {len(contracts)} migration contracts."
        )

        table_order = get_table_creation_order(contracts)

        print(
            "[PASS] Foreign-key dependency ordering completed."
        )

        print()
        print("TABLE CREATION ORDER")
        print("-" * 40)

        for index, table_name in enumerate(table_order, start=1):
            print(f"{index:02d}. {table_name}")

        print()
        print("GENERATING SQL SCRIPTS")
        print("-" * 40)

        write_output(
            "01_create_schema.sql",
            generate_schema_script(),
        )

        write_output(
            "02_create_tables.sql",
            generate_table_script(contracts, table_order),
        )

        write_output(
            "03_create_constraints.sql",
            generate_constraint_script(contracts, table_order),
        )

    except Exception as exc:
        print(f"[FAIL] DDL generation failed: {exc}")
        return 1

    print()
    print("=" * 75)
    print("RESULT: SUCCESS - Azure SQL DDL scripts generated.")
    print("=" * 75)

    return 0


if __name__ == "__main__":
    sys.exit(main())
