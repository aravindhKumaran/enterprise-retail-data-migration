
from pathlib import Path
import sys
import yaml


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

CONTRACTS_DIR = Path(__file__).resolve().parent
TABLES_DIR = CONTRACTS_DIR / "tables"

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

EXPECTED_SOURCE = {
    "platform": "postgresql",
    "database": "retail_legacy",
    "schema": "tpch",
}

EXPECTED_TARGET = {
    "platform": "azure_sql",
    "database": "retail_modernized",
    "schema": "retail",
}

REQUIRED_AUDIT_COLUMNS = {
    "created_at",
    "updated_at",
    "created_by",
    "updated_by",
    "is_deleted",
    "deleted_at",
}

REQUIRED_SECTIONS = {
    "contract",
    "source",
    "target",
    "columns",
    "constraints",
    "defaults",
}


# ---------------------------------------------------------------------
# VALIDATION HELPERS
# ---------------------------------------------------------------------

def require_mapping(value, description):
    if not isinstance(value, dict):
        raise ValueError(f"{description} must be a YAML mapping.")


def require_non_empty_string(value, description):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{description} must be a non-empty string.")


def validate_location(location, expected, description):
    require_mapping(location, description)

    for field, expected_value in expected.items():
        actual_value = location.get(field)

        if actual_value != expected_value:
            raise ValueError(
                f"{description}.{field}: expected "
                f"'{expected_value}', found '{actual_value}'."
            )

    require_non_empty_string(
        location.get("table"),
        f"{description}.table",
    )


def validate_columns(columns, table_name):
    if not isinstance(columns, list) or not columns:
        raise ValueError("columns must be a non-empty YAML list.")

    column_names = set()

    for index, column in enumerate(columns):
        description = f"columns[{index}]"

        require_mapping(column, description)

        name = column.get("name")
        require_non_empty_string(name, f"{description}.name")

        if name in column_names:
            raise ValueError(f"Duplicate column definition: '{name}'.")

        column_names.add(name)

        for field in (
            "source_type",
            "target_type",
            "source_nullable",
            "target_nullable",
            "transformation",
        ):
            if field not in column:
                raise ValueError(
                    f"Column '{name}' is missing required field '{field}'."
                )

        for field in ("source_nullable", "target_nullable"):
            if not isinstance(column[field], bool):
                raise ValueError(
                    f"Column '{name}': '{field}' must be true or false."
                )

        require_non_empty_string(
            column["source_type"],
            f"Column '{name}'.source_type",
        )
        require_non_empty_string(
            column["target_type"],
            f"Column '{name}'.target_type",
        )
        require_non_empty_string(
            column["transformation"],
            f"Column '{name}'.transformation",
        )

        for field in (
            "source_length",
            "source_precision",
            "source_scale",
            "target_length",
            "target_precision",
            "target_scale",
        ):
            if field in column:
                value = column[field]

                if not isinstance(value, int) or isinstance(value, bool):
                    raise ValueError(
                        f"Column '{name}': '{field}' must be an integer."
                    )

                if value < 0:
                    raise ValueError(
                        f"Column '{name}': '{field}' cannot be negative."
                    )

    missing_audit_columns = REQUIRED_AUDIT_COLUMNS - column_names

    if missing_audit_columns:
        raise ValueError(
            "Missing required audit columns: "
            + ", ".join(sorted(missing_audit_columns))
        )

    return column_names


def validate_constraints(constraints, column_names, table_name):
    require_mapping(constraints, "constraints")

    primary_key = constraints.get("primary_key")

    require_mapping(primary_key, "constraints.primary_key")

    require_non_empty_string(
        primary_key.get("name"),
        "Primary key name",
    )

    primary_key_columns = primary_key.get("columns")

    if not isinstance(primary_key_columns, list) or not primary_key_columns:
        raise ValueError("Primary key must contain at least one column.")

    if len(primary_key_columns) != len(set(primary_key_columns)):
        raise ValueError("Primary key contains duplicate columns.")

    for column in primary_key_columns:
        if column not in column_names:
            raise ValueError(
                f"Primary key references undefined column '{column}'."
            )

    foreign_keys = constraints.get("foreign_keys")

    if not isinstance(foreign_keys, list):
        raise ValueError("foreign_keys must be a YAML list.")

    foreign_key_names = set()

    for index, foreign_key in enumerate(foreign_keys):
        description = f"foreign_keys[{index}]"

        require_mapping(foreign_key, description)

        name = foreign_key.get("name")
        require_non_empty_string(name, f"{description}.name")

        if name in foreign_key_names:
            raise ValueError(f"Duplicate foreign key name '{name}'.")

        foreign_key_names.add(name)

        source_columns = foreign_key.get("columns")

        if not isinstance(source_columns, list) or not source_columns:
            raise ValueError(
                f"Foreign key '{name}' must contain source columns."
            )

        if len(source_columns) != len(set(source_columns)):
            raise ValueError(
                f"Foreign key '{name}' contains duplicate source columns."
            )

        for column in source_columns:
            if column not in column_names:
                raise ValueError(
                    f"Foreign key '{name}' references undefined "
                    f"source column '{column}'."
                )

        reference = foreign_key.get("references")
        require_mapping(reference, f"Foreign key '{name}' references")

        for field in ("schema", "table"):
            require_non_empty_string(
                reference.get(field),
                f"Foreign key '{name}' reference {field}",
            )

        referenced_columns = reference.get("columns")

        if not isinstance(referenced_columns, list) or not referenced_columns:
            raise ValueError(
                f"Foreign key '{name}' must contain referenced columns."
            )

        if len(source_columns) != len(referenced_columns):
            raise ValueError(
                f"Foreign key '{name}' has different numbers of "
                "source and referenced columns."
            )

    for section in ("unique_constraints", "check_constraints"):
        value = constraints.get(section)

        if not isinstance(value, list):
            raise ValueError(f"{section} must be a YAML list.")

    return foreign_keys


def validate_defaults(defaults, column_names):
    if not isinstance(defaults, list):
        raise ValueError("defaults must be a YAML list.")

    default_columns = set()

    for index, default in enumerate(defaults):
        description = f"defaults[{index}]"

        require_mapping(default, description)

        column = default.get("column")

        require_non_empty_string(column, f"{description}.column")

        if column not in column_names:
            raise ValueError(
                f"Default references undefined column '{column}'."
            )

        if column in default_columns:
            raise ValueError(
                f"Duplicate default definition for column '{column}'."
            )

        if "value" not in default:
            raise ValueError(
                f"Default for column '{column}' is missing its value."
            )

        default_columns.add(column)


# ---------------------------------------------------------------------
# LOAD AND VALIDATE INDIVIDUAL CONTRACTS
# ---------------------------------------------------------------------

def load_contract(file_path):
    with file_path.open("r", encoding="utf-8-sig") as file:
        contract = yaml.safe_load(file)

    require_mapping(contract, "Contract root")

    missing_sections = REQUIRED_SECTIONS - set(contract.keys())

    if missing_sections:
        raise ValueError(
            "Missing required sections: "
            + ", ".join(sorted(missing_sections))
        )

    metadata = contract["contract"]
    require_mapping(metadata, "contract")

    require_non_empty_string(metadata.get("name"), "contract.name")
    require_non_empty_string(metadata.get("version"), "contract.version")
    require_non_empty_string(
        metadata.get("description"),
        "contract.description",
    )

    table_name = metadata["name"]

    validate_location(
        contract["source"],
        EXPECTED_SOURCE,
        "source",
    )

    validate_location(
        contract["target"],
        EXPECTED_TARGET,
        "target",
    )

    if contract["source"]["table"] != table_name:
        raise ValueError(
            "contract.name does not match source.table."
        )

    if contract["target"]["table"] != table_name:
        raise ValueError(
            "contract.name does not match target.table."
        )

    column_names = validate_columns(
        contract["columns"],
        table_name,
    )

    foreign_keys = validate_constraints(
        contract["constraints"],
        column_names,
        table_name,
    )

    validate_defaults(
        contract["defaults"],
        column_names,
    )

    return {
        "name": table_name,
        "source_table": contract["source"]["table"],
        "target_table": contract["target"]["table"],
        "columns": column_names,
        "primary_key": contract["constraints"]["primary_key"]["columns"],
        "foreign_keys": foreign_keys,
    }


# ---------------------------------------------------------------------
# CROSS-TABLE VALIDATION
# ---------------------------------------------------------------------

def validate_dependencies(contracts):
    errors = []

    contract_names = set(contracts.keys())

    for table_name, contract in contracts.items():
        for foreign_key in contract["foreign_keys"]:
            name = foreign_key["name"]
            reference = foreign_key["references"]

            referenced_table = reference["table"]
            referenced_schema = reference["schema"]

            if referenced_schema != EXPECTED_TARGET["schema"]:
                errors.append(
                    f"{table_name}.{name}: expected referenced schema "
                    f"'{EXPECTED_TARGET['schema']}', "
                    f"found '{referenced_schema}'."
                )
                continue

            if referenced_table not in contract_names:
                errors.append(
                    f"{table_name}.{name}: referenced table "
                    f"'{referenced_table}' has no contract."
                )
                continue

            referenced_contract = contracts[referenced_table]
            referenced_columns = set(
                referenced_contract["columns"]
            )

            for column in reference["columns"]:
                if column not in referenced_columns:
                    errors.append(
                        f"{table_name}.{name}: referenced column "
                        f"'{referenced_table}.{column}' "
                        "does not exist in its contract."
                    )

            # A foreign key must reference a primary key in this
            # project's current contract design.
            if reference["columns"] != referenced_contract["primary_key"]:
                errors.append(
                    f"{table_name}.{name}: referenced columns "
                    f"do not match the primary key of "
                    f"'{referenced_table}'."
                )

    return errors


# ---------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------

def main():
    print("=" * 70)
    print("POSTGRESQL TO AZURE SQL - CONTRACT VALIDATION")
    print("=" * 70)

    failed = False
    contracts = {}

    if not TABLES_DIR.exists():
        print(f"[FAIL] Contracts directory not found: {TABLES_DIR}")
        return 1

    # Check expected files and validate each contract.

    for filename in EXPECTED_FILES:
        file_path = TABLES_DIR / filename

        try:
            if not file_path.exists():
                raise FileNotFoundError("Contract file not found.")

            contract = load_contract(file_path)

            table_name = contract["name"]

            if table_name in contracts:
                raise ValueError(
                    f"Duplicate contract name '{table_name}'."
                )

            expected_name = file_path.stem

            if table_name != expected_name:
                raise ValueError(
                    f"Contract name '{table_name}' does not match "
                    f"filename '{filename}'."
                )

            contracts[table_name] = contract

            print(
                f"[PASS] {filename} "
                f"({len(contract['columns'])} columns, "
                f"{len(contract['foreign_keys'])} foreign keys)"
            )

        except Exception as exc:
            print(f"[FAIL] {filename} - {exc}")
            failed = True

    # Check for unexpected YAML files.

    actual_files = {
        path.name
        for path in TABLES_DIR.glob("*.yaml")
    }

    expected_file_set = set(EXPECTED_FILES)

    unexpected_files = actual_files - expected_file_set

    for filename in sorted(unexpected_files):
        print(
            f"[WARN] Unexpected YAML file in tables directory: "
            f"{filename}"
        )

    # Validate cross-table relationships only if all expected
    # contracts were successfully loaded.

    if len(contracts) == len(EXPECTED_FILES):
        dependency_errors = validate_dependencies(contracts)

        if dependency_errors:
            failed = True

            for error in dependency_errors:
                print(f"[FAIL] Dependency validation - {error}")
        else:
            print("[PASS] Cross-table foreign-key dependencies")

    print("-" * 70)

    if failed:
        print("RESULT: FAILED - Fix the reported contract issues.")
        return 1

    print(
        f"RESULT: PASSED - All {len(contracts)} contracts "
        "passed structural and dependency validation."
    )

    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
