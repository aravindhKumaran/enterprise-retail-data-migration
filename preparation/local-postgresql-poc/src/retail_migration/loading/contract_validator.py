
"""
Contract validation module.

Purpose:
    Validate YAML-based table contracts before any data-loading operation
    begins. This prevents malformed or unsupported configurations from
    causing failures during migration.

Validation coverage:
    1. Top-level contract structure and required sections.
    2. Table name and source configuration.
    3. Supported source type and file format.
    4. Target database, schema, and table configuration.
    5. Supported load strategy.
    6. Column definitions, data types, nullability, and duplicate columns.
    7. Primary key definitions and column references.
    8. Foreign key definitions, local column references, referenced
       table and column metadata, and composite-key consistency.

Testing performed:
    - Valid region.yaml contract successfully passes validation.
    - Invalid primary key column is rejected.
    - Invalid foreign key local column is rejected.
    - Unsupported source format is rejected.
    - Unsupported load strategy is rejected.

Design notes:
    This module performs individual contract validation only.
    Cross-table reference validation and comparison against the actual
    PostgreSQL schema are handled by separate validation components.
"""

from typing import Any


def validate_contract(contract: dict[str, Any]) -> None:
    """Validate the structure and configuration of a table contract."""

    # 1. Validate the top-level contract structure.
    if not isinstance(contract, dict):
        raise ValueError("Contract must be a dictionary.")

    table = contract.get("table")

    if not isinstance(table, dict):
        raise ValueError("Contract must contain a valid 'table' section.")

    required_sections = [
        "name",
        "source",
        "target",
        "load",
        "columns",
        "primary_key",
        "foreign_keys",
    ]

    missing_sections = [
        field for field in required_sections if field not in table
    ]

    if missing_sections:
        raise ValueError(
            "Missing required table contract fields: "
            + ", ".join(missing_sections)
        )

    # 2. Validate table name.
    table_name = table["name"]

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table name must be a non-empty string.")

    # 3. Validate source configuration.
    source = table["source"]

    if not isinstance(source, dict):
        raise ValueError("'source' must be a dictionary.")

    required_source_fields = [
        "type",
        "file_name",
        "format",
        "has_header",
        "trailing_delimiter",
    ]

    missing_fields = [
        field for field in required_source_fields if field not in source
    ]

    if missing_fields:
        raise ValueError(
            "Source configuration is missing fields: "
            + ", ".join(missing_fields)
        )

    if source["type"] != "file":
        raise ValueError(f"Unsupported source type: {source['type']}")

    if source["format"] != "pipe_delimited":
        raise ValueError(f"Unsupported source format: {source['format']}")

    if not isinstance(source["file_name"], str) or not source["file_name"].strip():
        raise ValueError("Source file name must be a non-empty string.")

    if not isinstance(source["has_header"], bool):
        raise ValueError("'has_header' must be a boolean.")

    if not isinstance(source["trailing_delimiter"], bool):
        raise ValueError("'trailing_delimiter' must be a boolean.")

    # 4. Validate target configuration.
    target = table["target"]

    if not isinstance(target, dict):
        raise ValueError("'target' must be a dictionary.")

    required_target_fields = ["type", "database", "schema", "table"]

    missing_fields = [
        field for field in required_target_fields if field not in target
    ]

    if missing_fields:
        raise ValueError(
            "Target configuration is missing fields: "
            + ", ".join(missing_fields)
        )

    if target["type"] != "postgresql":
        raise ValueError(f"Unsupported target type: {target['type']}")

    for field in ["database", "schema", "table"]:
        value = target[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Target '{field}' must be a non-empty string."
            )

    if target["table"] != table_name:
        raise ValueError(
            "Target table name must match the contract table name."
        )

    # 5. Validate load configuration.
    load = table["load"]

    if not isinstance(load, dict):
        raise ValueError("'load' must be a dictionary.")

    if "strategy" not in load:
        raise ValueError("Load configuration must define a strategy.")

    if load["strategy"] != "full":
        raise ValueError(
            f"Unsupported load strategy: {load['strategy']}"
        )

    # 6. Validate column definitions.
    columns = table["columns"]

    if not isinstance(columns, list) or not columns:
        raise ValueError("Contract must define at least one column.")

    column_names: list[str] = []

    for column in columns:
        if not isinstance(column, dict):
            raise ValueError("Each column definition must be a dictionary.")

        required_column_fields = ["name", "data_type", "nullable"]

        missing_fields = [
            field for field in required_column_fields if field not in column
        ]

        if missing_fields:
            raise ValueError(
                "Column definition is missing fields: "
                + ", ".join(missing_fields)
            )

        column_name = column["name"]
        data_type = column["data_type"]

        if not isinstance(column_name, str) or not column_name.strip():
            raise ValueError("Column name must be a non-empty string.")

        if not isinstance(data_type, str) or not data_type.strip():
            raise ValueError(
                f"Invalid data type for column: {column_name}"
            )

        if not isinstance(column["nullable"], bool):
            raise ValueError(
                f"Column '{column_name}' must have a boolean nullable value."
            )

        if column_name in column_names:
            raise ValueError(f"Duplicate column name: {column_name}")

        column_names.append(column_name)

    # 7. Validate primary key definitions.
    primary_key = table["primary_key"]

    if not isinstance(primary_key, list):
        raise ValueError("'primary_key' must be a list.")

    if not primary_key:
        raise ValueError("Primary key must contain at least one column.")

    for key_column in primary_key:
        if not isinstance(key_column, str) or not key_column.strip():
            raise ValueError(
                "Primary key column names must be non-empty strings."
            )

        if key_column not in column_names:
            raise ValueError(
                f"Primary key references undefined column: {key_column}"
            )

    if len(primary_key) != len(set(primary_key)):
        raise ValueError("Primary key contains duplicate column references.")

    # 8. Validate foreign key definitions.
    foreign_keys = table["foreign_keys"]

    if not isinstance(foreign_keys, list):
        raise ValueError("'foreign_keys' must be a list.")

    foreign_key_names: list[str] = []

    for foreign_key in foreign_keys:
        if not isinstance(foreign_key, dict):
            raise ValueError("Each foreign key must be a dictionary.")

        required_fields = ["name", "columns", "references"]

        missing_fields = [
            field for field in required_fields if field not in foreign_key
        ]

        if missing_fields:
            raise ValueError(
                "Foreign key is missing fields: "
                + ", ".join(missing_fields)
            )

        foreign_key_name = foreign_key["name"]

        if (
            not isinstance(foreign_key_name, str)
            or not foreign_key_name.strip()
        ):
            raise ValueError("Foreign key name must be a non-empty string.")

        if foreign_key_name in foreign_key_names:
            raise ValueError(
                f"Duplicate foreign key name: {foreign_key_name}"
            )

        foreign_key_names.append(foreign_key_name)

        # Validate local columns.
        local_columns = foreign_key["columns"]

        if not isinstance(local_columns, list) or not local_columns:
            raise ValueError(
                f"Foreign key '{foreign_key_name}' must define local columns."
            )

        for column_name in local_columns:
            if not isinstance(column_name, str) or not column_name.strip():
                raise ValueError(
                    f"Foreign key '{foreign_key_name}' contains "
                    "an invalid local column name."
                )

            if column_name not in column_names:
                raise ValueError(
                    f"Foreign key references undefined local column: "
                    f"{column_name}"
                )

        if len(local_columns) != len(set(local_columns)):
            raise ValueError(
                f"Foreign key '{foreign_key_name}' contains "
                "duplicate local columns."
            )

        # Validate referenced table and columns.
        references = foreign_key["references"]

        if not isinstance(references, dict):
            raise ValueError(
                f"Foreign key '{foreign_key_name}' references "
                "must be a dictionary."
            )

        required_reference_fields = ["table", "columns"]

        missing_fields = [
            field
            for field in required_reference_fields
            if field not in references
        ]

        if missing_fields:
            raise ValueError(
                f"Foreign key '{foreign_key_name}' references are missing: "
                + ", ".join(missing_fields)
            )

        referenced_table = references["table"]
        referenced_columns = references["columns"]

        if (
            not isinstance(referenced_table, str)
            or not referenced_table.strip()
        ):
            raise ValueError(
                f"Foreign key '{foreign_key_name}' must define "
                "a valid referenced table."
            )

        if not isinstance(referenced_columns, list) or not referenced_columns:
            raise ValueError(
                f"Foreign key '{foreign_key_name}' must define "
                "referenced columns."
            )

        for column_name in referenced_columns:
            if not isinstance(column_name, str) or not column_name.strip():
                raise ValueError(
                    f"Foreign key '{foreign_key_name}' contains "
                    "an invalid referenced column name."
                )

        if len(referenced_columns) != len(set(referenced_columns)):
            raise ValueError(
                f"Foreign key '{foreign_key_name}' contains "
                "duplicate referenced columns."
            )

        if len(local_columns) != len(referenced_columns):
            raise ValueError(
                f"Foreign key '{foreign_key_name}' has mismatched "
                "local and referenced column counts."
            )
