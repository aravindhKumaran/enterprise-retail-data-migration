
import json
import sys
from pathlib import Path


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

CONTRACTS_DIR = Path(__file__).resolve().parent
TABLES_DIR = CONTRACTS_DIR / "tables"
CONFIG_FILE = CONTRACTS_DIR / "migration_config.json"

EXPECTED_FILES = [
    "customer.json",
    "orders.json",
    "lineitem.json",
    "nation.json",
    "part.json",
    "partsupp.json",
    "region.json",
    "supplier.json",
]

EXPECTED_SOURCE = {
    "database": "retail_legacy",
    "schema": "tpch",
}

EXPECTED_TARGET = {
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

REQUIRED_CONTRACT_SECTIONS = {
    "contract",
    "source",
    "target",
    "columns",
    "constraints",
    "defaults",
}

EXPECTED_MIGRATION_TABLES = {
    Path(filename).stem for filename in EXPECTED_FILES
}


# ---------------------------------------------------------------------
# GENERAL VALIDATION HELPERS
# ---------------------------------------------------------------------

def require_mapping(value, description):
    if not isinstance(value, dict):
        raise ValueError(
            f"{description} must be a JSON object."
        )


def require_list(value, description, allow_empty=True):
    if not isinstance(value, list):
        raise ValueError(
            f"{description} must be a JSON array."
        )

    if not allow_empty and not value:
        raise ValueError(
            f"{description} must not be empty."
        )


def require_non_empty_string(value, description):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"{description} must be a non-empty string."
        )


def require_boolean(value, description):
    if not isinstance(value, bool):
        raise ValueError(
            f"{description} must be true or false."
        )


def require_integer(value, description):
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
    ):
        raise ValueError(
            f"{description} must be an integer."
        )


def require_positive_integer(value, description):
    require_integer(value, description)

    if value <= 0:
        raise ValueError(
            f"{description} must be a positive integer."
        )


def require_allowed_value(value, allowed, description):
    if value not in allowed:
        raise ValueError(
            f"{description} must be one of "
            f"{sorted(allowed)}. Found '{value}'."
        )


def load_json(file_path):
    with file_path.open(
        "r",
        encoding="utf-8-sig",
    ) as file:
        return json.load(file)


# ---------------------------------------------------------------------
# DATA TYPE VALIDATION
# ---------------------------------------------------------------------

# These are the data types currently used by the migration contracts.
SOURCE_TYPES = {
    "integer",
    "bigint",
    "smallint",
    "varchar",
    "char",
    "numeric",
    "decimal",
    "date",
    "timestamptz",
    "boolean",
}

TARGET_TYPES = {
    "int",
    "bigint",
    "smallint",
    "varchar",
    "nvarchar",
    "char",
    "nchar",
    "decimal",
    "numeric",
    "date",
    "datetimeoffset",
    "bit",
}


LENGTH_TYPES = {
    "varchar",
    "nvarchar",
    "char",
    "nchar",
}

DECIMAL_TYPES = {
    "numeric",
    "decimal",
}


def validate_type_definition(
    column,
    side,
    supported_types,
):
    """
    Validate source or target type-specific metadata.

    Examples:
        varchar(25)       -> length required
        numeric(15, 2)    -> precision and scale required
        datetimeoffset(7) -> precision required, scale forbidden
        integer           -> no additional metadata
    """

    name = column["name"]
    type_field = f"{side}_type"
    type_name = column[type_field].strip().lower()

    if type_name not in supported_types:
        raise ValueError(
            f"Column '{name}': unsupported {side} type "
            f"'{type_name}'."
        )

    length_field = f"{side}_length"
    precision_field = f"{side}_precision"
    scale_field = f"{side}_scale"

    length = column.get(length_field)
    precision = column.get(precision_field)
    scale = column.get(scale_field)

    # Character types require length.
    if type_name in LENGTH_TYPES:
        if length is None:
            raise ValueError(
                f"Column '{name}': {length_field} is required "
                f"for type '{type_name}'."
            )

        require_positive_integer(
            length,
            f"Column '{name}'.{length_field}",
        )

        if precision is not None or scale is not None:
            raise ValueError(
                f"Column '{name}': precision and scale "
                f"are not applicable to type '{type_name}'."
            )

    # Numeric and decimal types require precision and scale.
    elif type_name in DECIMAL_TYPES:
        if precision is None:
            raise ValueError(
                f"Column '{name}': {precision_field} is required "
                f"for type '{type_name}'."
            )

        if scale is None:
            raise ValueError(
                f"Column '{name}': {scale_field} is required "
                f"for type '{type_name}'."
            )

        require_positive_integer(
            precision,
            f"Column '{name}'.{precision_field}",
        )

        require_integer(
            scale,
            f"Column '{name}'.{scale_field}",
        )

        if precision > 38:
            raise ValueError(
                f"Column '{name}': {precision_field} "
                "cannot exceed 38 for the target-compatible "
                "decimal definition."
            )

        if scale < 0 or scale > precision:
            raise ValueError(
                f"Column '{name}': scale must be between "
                "0 and precision."
            )

        if length is not None:
            raise ValueError(
                f"Column '{name}': length is not applicable "
                f"to type '{type_name}'."
            )

    # datetimeoffset supports fractional-second precision 0-7.
    elif type_name == "datetimeoffset":
        if precision is None:
            raise ValueError(
                f"Column '{name}': {precision_field} is required "
                "for datetimeoffset."
            )

        require_integer(
            precision,
            f"Column '{name}'.{precision_field}",
        )

        if not 0 <= precision <= 7:
            raise ValueError(
                f"Column '{name}': datetimeoffset precision "
                "must be between 0 and 7."
            )

        if scale is not None:
            raise ValueError(
                f"Column '{name}': scale is not applicable "
                "to type 'datetimeoffset'."
            )

        if length is not None:
            raise ValueError(
                f"Column '{name}': length is not applicable "
                "to type 'datetimeoffset'."
            )

    # Other scalar types do not accept length, precision or scale.
    else:
        if any(
            value is not None
            for value in (length, precision, scale)
        ):
            raise ValueError(
                f"Column '{name}': length, precision and scale "
                f"are not applicable to type '{type_name}'."
            )


# ---------------------------------------------------------------------
# TABLE COLUMN VALIDATION
# ---------------------------------------------------------------------

def validate_columns(columns, table_name):
    require_list(
        columns,
        f"{table_name}.columns",
        allow_empty=False,
    )

    column_names = set()

    for index, column in enumerate(columns):
        description = f"columns[{index}]"

        require_mapping(column, description)

        name = column.get("name")

        require_non_empty_string(
            name,
            f"{description}.name",
        )

        if name in column_names:
            raise ValueError(
                f"Duplicate column definition: '{name}'."
            )

        column_names.add(name)

        required_fields = (
            "source_type",
            "target_type",
            "source_nullable",
            "target_nullable",
        )

        for field in required_fields:
            if field not in column:
                raise ValueError(
                    f"Column '{name}' is missing "
                    f"required field '{field}'."
                )

        for field in (
            "source_type",
            "target_type",
        ):
            require_non_empty_string(
                column[field],
                f"Column '{name}'.{field}",
            )

        for field in (
            "source_nullable",
            "target_nullable",
        ):
            require_boolean(
                column[field],
                f"Column '{name}'.{field}",
            )

        validate_type_definition(
            column,
            "source",
            SOURCE_TYPES,
        )

        validate_type_definition(
            column,
            "target",
            TARGET_TYPES,
        )

    missing_audit_columns = (
        REQUIRED_AUDIT_COLUMNS - column_names
    )

    if missing_audit_columns:
        raise ValueError(
            "Missing required audit columns: "
            + ", ".join(sorted(missing_audit_columns))
        )

    return column_names


# ---------------------------------------------------------------------
# PRIMARY KEY AND FOREIGN KEY VALIDATION
# ---------------------------------------------------------------------

def validate_constraints(
    constraints,
    column_names,
    table_name,
):
    require_mapping(constraints, "constraints")

    primary_key = constraints.get("primary_key")

    require_mapping(
        primary_key,
        "constraints.primary_key",
    )

    require_non_empty_string(
        primary_key.get("name"),
        "Primary key name",
    )

    primary_key_columns = primary_key.get("columns")

    require_list(
        primary_key_columns,
        "Primary key columns",
        allow_empty=False,
    )

    for column in primary_key_columns:
        require_non_empty_string(
            column,
            "Primary key column",
        )

        if column not in column_names:
            raise ValueError(
                f"Primary key references undefined "
                f"column '{column}'."
            )

    if len(primary_key_columns) != len(set(primary_key_columns)):
        raise ValueError(
            "Primary key contains duplicate columns."
        )

    foreign_keys = constraints.get("foreign_keys")

    require_list(
        foreign_keys,
        "constraints.foreign_keys",
    )

    foreign_key_names = set()

    for index, foreign_key in enumerate(foreign_keys):
        description = f"foreign_keys[{index}]"

        require_mapping(foreign_key, description)

        name = foreign_key.get("name")

        require_non_empty_string(
            name,
            f"{description}.name",
        )

        if name in foreign_key_names:
            raise ValueError(
                f"Duplicate foreign key name '{name}'."
            )

        foreign_key_names.add(name)

        source_columns = foreign_key.get("columns")

        require_list(
            source_columns,
            f"Foreign key '{name}' source columns",
            allow_empty=False,
        )

        for column in source_columns:
            require_non_empty_string(
                column,
                f"Foreign key '{name}' source column",
            )

            if column not in column_names:
                raise ValueError(
                    f"Foreign key '{name}' references "
                    f"undefined source column '{column}'."
                )

        if len(source_columns) != len(set(source_columns)):
            raise ValueError(
                f"Foreign key '{name}' contains "
                "duplicate source columns."
            )

        reference = foreign_key.get("references")

        require_mapping(
            reference,
            f"Foreign key '{name}' references",
        )

        require_non_empty_string(
            reference.get("table"),
            f"Foreign key '{name}' reference table",
        )

        referenced_columns = reference.get("columns")

        require_list(
            referenced_columns,
            f"Foreign key '{name}' referenced columns",
            allow_empty=False,
        )

        for column in referenced_columns:
            require_non_empty_string(
                column,
                f"Foreign key '{name}' referenced column",
            )

        if len(referenced_columns) != len(set(referenced_columns)):
            raise ValueError(
                f"Foreign key '{name}' contains "
                "duplicate referenced columns."
            )

        if len(source_columns) != len(referenced_columns):
            raise ValueError(
                f"Foreign key '{name}' has different numbers "
                "of source and referenced columns."
            )

    return foreign_keys


# ---------------------------------------------------------------------
# DEFAULT VALIDATION
# ---------------------------------------------------------------------

def validate_defaults(defaults, column_names):
    require_list(defaults, "defaults")

    default_columns = set()

    for index, default in enumerate(defaults):
        description = f"defaults[{index}]"

        require_mapping(default, description)

        column = default.get("column")

        require_non_empty_string(
            column,
            f"{description}.column",
        )

        if column not in column_names:
            raise ValueError(
                f"Default references undefined "
                f"column '{column}'."
            )

        if column in default_columns:
            raise ValueError(
                f"Duplicate default definition "
                f"for column '{column}'."
            )

        if "value" not in default:
            raise ValueError(
                f"Default for column '{column}' "
                "is missing its value."
            )

        default_columns.add(column)


# ---------------------------------------------------------------------
# LOAD AND VALIDATE INDIVIDUAL JSON CONTRACTS
# ---------------------------------------------------------------------

def load_contract(file_path):
    contract = load_json(file_path)

    require_mapping(contract, "Contract root")

    missing_sections = (
        REQUIRED_CONTRACT_SECTIONS - set(contract.keys())
    )

    if missing_sections:
        raise ValueError(
            "Missing required sections: "
            + ", ".join(sorted(missing_sections))
        )

    metadata = contract["contract"]

    require_mapping(metadata, "contract")

    require_non_empty_string(
        metadata.get("name"),
        "contract.name",
    )

    require_non_empty_string(
        metadata.get("version"),
        "contract.version",
    )

    table_name = metadata["name"]

    source = contract["source"]
    target = contract["target"]

    require_mapping(source, "source")
    require_mapping(target, "target")

    require_non_empty_string(
        source.get("table"),
        "source.table",
    )

    require_non_empty_string(
        target.get("table"),
        "target.table",
    )

    if source["table"] != table_name:
        raise ValueError(
            "contract.name does not match source.table."
        )

    if target["table"] != table_name:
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
        "source_table": source["table"],
        "target_table": target["table"],
        "columns": column_names,
        "column_definitions": contract["columns"],
        "primary_key": (
            contract["constraints"]["primary_key"]["columns"]
        ),
        "foreign_keys": foreign_keys,
    }


# ---------------------------------------------------------------------
# CROSS-TABLE FOREIGN KEY VALIDATION
# ---------------------------------------------------------------------

def validate_dependencies(contracts):
    errors = []

    contract_names = set(contracts.keys())

    for table_name, contract in contracts.items():
        for foreign_key in contract["foreign_keys"]:
            name = foreign_key["name"]
            reference = foreign_key["references"]

            referenced_table = reference["table"]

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

            if (
                reference["columns"]
                != referenced_contract["primary_key"]
            ):
                errors.append(
                    f"{table_name}.{name}: referenced columns "
                    f"do not match the primary key of "
                    f"'{referenced_table}'."
                )

    return errors


# ---------------------------------------------------------------------
# MASTER MIGRATION CONFIGURATION
# ---------------------------------------------------------------------

def load_migration_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"Migration configuration not found: {CONFIG_FILE}"
        )

    config = load_json(CONFIG_FILE)

    require_mapping(
        config,
        "Migration configuration root",
    )

    return config


def validate_migration_config(config):
    errors = []

    try:
        require_non_empty_string(
            config.get("config_version"),
            "config_version",
        )

        if config["config_version"] != "1.0":
            raise ValueError(
                "Unsupported config_version. Expected '1.0'."
            )

    except (ValueError, KeyError) as exc:
        errors.append(str(exc))

    # Migration settings.
    try:
        migration = config.get("migration")

        require_mapping(migration, "migration")

        require_non_empty_string(
            migration.get("name"),
            "migration.name",
        )

        require_allowed_value(
            migration.get("mode"),
            {"offline"},
            "migration.mode",
        )

        require_allowed_value(
            migration.get("strategy"),
            {"full_load"},
            "migration.strategy",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Source settings.
    try:
        source = config.get("source")

        require_mapping(source, "source")

        for field, expected_value in EXPECTED_SOURCE.items():
            actual_value = source.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"source.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        require_non_empty_string(
            source.get("linked_service"),
            "source.linked_service",
        )

        require_allowed_value(
            source.get("consistency"),
            {"frozen_snapshot"},
            "source.consistency",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Target settings.
    try:
        target = config.get("target")

        require_mapping(target, "target")

        for field, expected_value in EXPECTED_TARGET.items():
            actual_value = target.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"target.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        require_non_empty_string(
            target.get("linked_service"),
            "target.linked_service",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Execution settings.
    try:
        execution = config.get("execution")

        require_mapping(execution, "execution")

        require_allowed_value(
            execution.get("table_execution"),
            {"dependency_order"},
            "execution.table_execution",
        )

        require_boolean(
            execution.get("continue_on_table_failure"),
            "execution.continue_on_table_failure",
        )

        require_boolean(
            execution.get("prevent_concurrent_runs"),
            "execution.prevent_concurrent_runs",
        )

        if execution["continue_on_table_failure"] is not False:
            raise ValueError(
                "execution.continue_on_table_failure "
                "must be false for the current migration."
            )

        if execution["prevent_concurrent_runs"] is not True:
            raise ValueError(
                "execution.prevent_concurrent_runs "
                "must be true for the current migration."
            )

    except ValueError as exc:
        errors.append(str(exc))

    # Staging settings.
    try:
        staging = config.get("staging")

        require_mapping(staging, "staging")

        require_non_empty_string(
            staging.get("schema"),
            "staging.schema",
        )

        require_allowed_value(
            staging.get("isolation"),
            {"migration_run"},
            "staging.isolation",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Promotion settings.
    try:
        promotion = config.get("promotion")

        require_mapping(promotion, "promotion")

        require_allowed_value(
            promotion.get("strategy"),
            {"controlled_full_load"},
            "promotion.strategy",
        )

        require_boolean(
            promotion.get("validate_before_promotion"),
            "promotion.validate_before_promotion",
        )

        if promotion["validate_before_promotion"] is not True:
            raise ValueError(
                "promotion.validate_before_promotion "
                "must be true."
            )

    except ValueError as exc:
        errors.append(str(exc))

    return errors


# ---------------------------------------------------------------------
# TABLE CONFIGURATION AND DEPENDENCY ORDER
# ---------------------------------------------------------------------

def validate_table_execution_config(config, contracts):
    errors = []

    table_entries = config.get("tables")

    if (
        not isinstance(table_entries, list)
        or not table_entries
    ):
        return [
            "tables must be a non-empty JSON array."
        ]

    configured_tables = {}

    for index, entry in enumerate(table_entries):
        description = f"tables[{index}]"

        try:
            require_mapping(entry, description)

            name = entry.get("name")

            require_non_empty_string(
                name,
                f"{description}.name",
            )

            contract_path = entry.get("contract")

            require_non_empty_string(
                contract_path,
                f"{description}.contract",
            )

            enabled = entry.get("enabled")

            require_boolean(
                enabled,
                f"{description}.enabled",
            )

            if name in configured_tables:
                raise ValueError(
                    f"Duplicate table configuration for '{name}'."
                )

            expected_contract_path = f"tables/{name}.json"

            if contract_path != expected_contract_path:
                raise ValueError(
                    f"Table '{name}': expected contract path "
                    f"'{expected_contract_path}', "
                    f"found '{contract_path}'."
                )

            if name not in EXPECTED_MIGRATION_TABLES:
                raise ValueError(
                    f"Unexpected configured table '{name}'."
                )

            if name not in contracts:
                raise ValueError(
                    f"Table '{name}' has no successfully "
                    "loaded contract."
                )

            configured_tables[name] = {
                "enabled": enabled,
            }

        except ValueError as exc:
            errors.append(str(exc))

    # Every contract must be represented in the configuration.
    missing_tables = (
        set(contracts) - set(configured_tables)
    )

    for name in sorted(missing_tables):
        errors.append(
            f"Contract '{name}' is missing "
            "from migration_config.json."
        )

    # Every expected table must be represented.
    missing_expected_tables = (
        EXPECTED_MIGRATION_TABLES - set(configured_tables)
    )

    for name in sorted(missing_expected_tables):
        if name not in missing_tables:
            errors.append(
                f"Expected table '{name}' is missing "
                "from migration_config.json."
            )

    # Enabled tables must have enabled parent tables.
    for table_name, details in configured_tables.items():
        if not details["enabled"]:
            continue

        contract = contracts.get(table_name)

        if not contract:
            continue

        for foreign_key in contract["foreign_keys"]:
            parent_table = foreign_key["references"]["table"]

            parent_details = configured_tables.get(parent_table)

            if parent_details is None:
                continue

            if not parent_details["enabled"]:
                errors.append(
                    f"{table_name}.{foreign_key['name']}: "
                    f"referenced parent table '{parent_table}' "
                    "is disabled, but the child table is enabled."
                )

    # Validate dependency order using the actual table array order.
    enabled_order = [
        entry["name"]
        for entry in table_entries
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("name"), str)
            and entry.get("enabled") is True
        )
    ]

    execution_positions = {
        name: index
        for index, name in enumerate(enabled_order)
    }

    for table_name in enabled_order:
        contract = contracts.get(table_name)

        if not contract:
            continue

        child_position = execution_positions[table_name]

        for foreign_key in contract["foreign_keys"]:
            parent_table = foreign_key["references"]["table"]

            if parent_table not in execution_positions:
                continue

            parent_position = execution_positions[parent_table]

            if parent_position >= child_position:
                errors.append(
                    f"Dependency order violation: parent table "
                    f"'{parent_table}' must execute before "
                    f"child table '{table_name}'."
                )

    if not errors:
        print("[PASS] Table contract references")
        print("[PASS] Table configuration")
        print("[PASS] Foreign-key dependency execution order")

        print("Configured execution sequence:")

        for index, table_name in enumerate(enabled_order, start=1):
            print(f"  {index}. {table_name}")

    return errors


# ---------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------

def main():
    print("=" * 70)
    print("POSTGRESQL TO AZURE SQL - JSON CONTRACT VALIDATION")
    print("=" * 70)

    failed = False
    contracts = {}

    if not TABLES_DIR.exists():
        print(
            f"[FAIL] Contracts directory not found: {TABLES_DIR}"
        )
        return 1

    # Load and validate individual JSON contracts.
    for filename in EXPECTED_FILES:
        file_path = TABLES_DIR / filename

        try:
            if not file_path.exists():
                raise FileNotFoundError(
                    "Contract file not found."
                )

            contract = load_contract(file_path)

            table_name = contract["name"]

            if table_name in contracts:
                raise ValueError(
                    f"Duplicate contract name '{table_name}'."
                )

            expected_name = file_path.stem

            if table_name != expected_name:
                raise ValueError(
                    f"Contract name '{table_name}' does not "
                    f"match filename '{filename}'."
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

    # Check for unexpected JSON files.
    actual_files = {
        path.name
        for path in TABLES_DIR.glob("*.json")
    }

    expected_file_set = set(EXPECTED_FILES)

    unexpected_files = actual_files - expected_file_set

    for filename in sorted(unexpected_files):
        print(
            f"[WARN] Unexpected JSON file in tables "
            f"directory: {filename}"
        )

    # Cross-table relationship validation.
    if len(contracts) == len(EXPECTED_FILES):
        dependency_errors = validate_dependencies(contracts)

        if dependency_errors:
            failed = True

            for error in dependency_errors:
                print(
                    f"[FAIL] Dependency validation - {error}"
                )
        else:
            print(
                "[PASS] Cross-table foreign-key dependencies"
            )

    else:
        print(
            "[SKIP] Cross-table validation: "
            "not all configured contracts loaded successfully."
        )

    # Master configuration validation.
    try:
        config = load_migration_config()

        config_errors = validate_migration_config(config)

        if config_errors:
            failed = True

            for error in config_errors:
                print(
                    f"[FAIL] Migration configuration - {error}"
                )
        else:
            print("[PASS] Master migration configuration")

        if len(contracts) == len(EXPECTED_FILES):
            table_errors = validate_table_execution_config(
                config,
                contracts,
            )

            if table_errors:
                failed = True

                for error in table_errors:
                    print(
                        f"[FAIL] Table configuration - {error}"
                    )

    except Exception as exc:
        print(
            f"[FAIL] Migration configuration - {exc}"
        )
        failed = True

    print("-" * 70)

    if failed:
        print(
            "RESULT: FAILED - Fix the reported configuration "
            "or contract issues."
        )
        print("=" * 70)
        return 1

    print(
        f"RESULT: PASSED - All {len(contracts)} contracts "
        "and migration configuration passed validation."
    )

    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
