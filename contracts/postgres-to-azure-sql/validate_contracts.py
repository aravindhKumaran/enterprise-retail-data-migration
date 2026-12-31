
from pathlib import Path
import sys
import yaml


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

CONTRACTS_DIR = Path(__file__).resolve().parent
TABLES_DIR = CONTRACTS_DIR / "tables"
CONFIG_FILE = CONTRACTS_DIR / "migration_config.yaml"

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

            if reference["columns"] != referenced_contract["primary_key"]:
                errors.append(
                    f"{table_name}.{name}: referenced columns "
                    f"do not match the primary key of "
                    f"'{referenced_table}'."
                )

    return errors


# ---------------------------------------------------------------------
# MIGRATION CONFIGURATION VALIDATION
# ---------------------------------------------------------------------

def load_migration_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"Migration configuration not found: {CONFIG_FILE}"
        )

    with CONFIG_FILE.open("r", encoding="utf-8-sig") as file:
        config = yaml.safe_load(file)

    require_mapping(config, "Migration configuration root")

    return config


def validate_execution_config(config, contracts):
    errors = []
    
    try:
        source = config.get("source")
        target = config.get("target")

        require_mapping(source, "configuration.source")
        require_mapping(target, "configuration.target")

        for field, expected_value in EXPECTED_SOURCE.items():
            actual_value = source.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"configuration.source.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        for field, expected_value in EXPECTED_TARGET.items():
            actual_value = target.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"configuration.target.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        require_non_empty_string(
            source.get("linked_service"),
            "configuration.source.linked_service",
        )

        require_non_empty_string(
            target.get("linked_service"),
            "configuration.target.linked_service",
        )

    except ValueError as exc:
        errors.append(str(exc))

    execution = config.get("execution")

    try:
        require_mapping(execution, "execution")

        if execution.get("orchestration") != "metadata_driven":
            raise ValueError(
                "execution.orchestration must be 'metadata_driven'."
            )

        if execution.get("table_execution") != "dependency_order":
            raise ValueError(
                "execution.table_execution must be 'dependency_order'."
            )

        if not isinstance(execution.get("continue_on_table_failure"), bool):
            raise ValueError(
                "execution.continue_on_table_failure must be true or false."
            )

    except ValueError as exc:
        errors.append(str(exc))

    table_entries = config.get("tables")

    if not isinstance(table_entries, list) or not table_entries:
        errors.append("configuration.tables must be a non-empty YAML list.")
        return errors

    configured_tables = {}
    execution_orders = {}

    for index, entry in enumerate(table_entries):
        description = f"tables[{index}]"

        try:
            require_mapping(entry, description)

            name = entry.get("name")
            require_non_empty_string(name, f"{description}.name")

            contract_path = entry.get("contract")
            require_non_empty_string(
                contract_path,
                f"{description}.contract",
            )

            enabled = entry.get("enabled")

            if not isinstance(enabled, bool):
                raise ValueError(
                    f"{description}.enabled must be true or false."
                )

            if name in configured_tables:
                raise ValueError(
                    f"Duplicate table configuration for '{name}'."
                )

            expected_contract_path = f"tables/{name}.yaml"

            if contract_path != expected_contract_path:
                raise ValueError(
                    f"Table '{name}': expected contract path "
                    f"'{expected_contract_path}', found '{contract_path}'."
                )

            if name not in contracts:
                raise ValueError(
                    f"Table '{name}' has no successfully loaded contract."
                )

            execution_order = entry.get("execution_order")

            if (
                not isinstance(execution_order, int)
                or isinstance(execution_order, bool)
                or execution_order <= 0
            ):
                raise ValueError(
                    f"Table '{name}': execution_order must be "
                    "a positive integer."
                )

            if execution_order in execution_orders:
                raise ValueError(
                    f"Duplicate execution_order {execution_order}: "
                    f"tables '{execution_orders[execution_order]}' "
                    f"and '{name}'."
                )

            configured_tables[name] = {
                "enabled": enabled,
                "execution_order": execution_order,
            }

            execution_orders[execution_order] = name

        except ValueError as exc:
            errors.append(str(exc))

    # Every contract must be represented in the migration configuration.

    missing_tables = set(contracts) - set(configured_tables)

    for name in sorted(missing_tables):
        errors.append(
            f"Contract '{name}' is missing from migration_config.yaml."
        )

    unexpected_tables = set(configured_tables) - set(contracts)

    for name in sorted(unexpected_tables):
        errors.append(
            f"Configured table '{name}' has no valid table contract."
        )

    enabled_tables = {
        name: details
        for name, details in configured_tables.items()
        if details["enabled"]
    }

    # Enabled tables must have a continuous sequence starting at 1.

    enabled_orders = sorted(
        details["execution_order"]
        for details in enabled_tables.values()
    )

    expected_orders = list(range(1, len(enabled_tables) + 1))

    if enabled_orders != expected_orders:
        errors.append(
            "Enabled table execution_order values must form a "
            f"continuous sequence starting at 1. "
            f"Expected {expected_orders}, found {enabled_orders}."
        )

    # Validate execution order against foreign-key dependencies.

    for table_name, details in enabled_tables.items():
        contract = contracts.get(table_name)

        if not contract:
            continue

        child_order = details["execution_order"]

        for foreign_key in contract["foreign_keys"]:
            reference = foreign_key["references"]
            parent_table = reference["table"]

            if parent_table not in configured_tables:
                continue

            parent_details = configured_tables[parent_table]

            if not parent_details["enabled"]:
                errors.append(
                    f"{table_name}.{foreign_key['name']}: referenced "
                    f"parent table '{parent_table}' is disabled, "
                    "but the child table is enabled."
                )
                continue

            parent_order = parent_details["execution_order"]

            if parent_order >= child_order:
                errors.append(
                    f"Dependency order violation: parent table "
                    f"'{parent_table}' (order {parent_order}) must "
                    f"execute before child table '{table_name}' "
                    f"(order {child_order})."
                )

    if not errors:
        ordered_tables = sorted(
            enabled_tables.items(),
            key=lambda item: item[1]["execution_order"],
        )

        print("[PASS] Migration configuration structure")
        print("[PASS] Source and target configuration")
        print("[PASS] Table contract references")
        print("[PASS] Execution order uniqueness and continuity")
        print("[PASS] Foreign-key dependency execution order")

        print("Configured execution sequence:")

        for table_name, details in ordered_tables:
            print(
                f"  {details['execution_order']}. {table_name}"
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

    # Load and validate individual contracts.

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

    # Validate cross-table relationships.

    if len(contracts) == len(EXPECTED_FILES):
        dependency_errors = validate_dependencies(contracts)

        if dependency_errors:
            failed = True

            for error in dependency_errors:
                print(f"[FAIL] Dependency validation - {error}")
        else:
            print("[PASS] Cross-table foreign-key dependencies")

    else:
        print(
            "[SKIP] Cross-table dependency validation: "
            "not all contracts loaded successfully."
        )

    # Validate migration configuration only when all contracts
    # have loaded successfully.

    if len(contracts) == len(EXPECTED_FILES):
        try:
            config = load_migration_config()

            config_errors = validate_execution_config(
                config,
                contracts,
            )

            if config_errors:
                failed = True

                for error in config_errors:
                    print(f"[FAIL] Configuration validation - {error}")

        except Exception as exc:
            print(f"[FAIL] Migration configuration - {exc}")
            failed = True

    else:
        print(
            "[SKIP] Migration configuration validation: "
            "not all contracts loaded successfully."
        )

    print("-" * 70)

    if failed:
        print("RESULT: FAILED - Fix the reported contract issues.")
        return 1

    print(
        f"RESULT: PASSED - All {len(contracts)} contracts and "
        "migration configuration passed validation."
    )

    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
