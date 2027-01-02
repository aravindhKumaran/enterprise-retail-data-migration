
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
        raise ValueError(
            f"{description} must be a non-empty string."
        )


def require_boolean(value, description):
    if not isinstance(value, bool):
        raise ValueError(
            f"{description} must be true or false."
        )


def require_positive_integer(value, description):
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value <= 0
    ):
        raise ValueError(
            f"{description} must be a positive integer."
        )


def require_allowed_value(value, allowed, description):
    if value not in allowed:
        raise ValueError(
            f"{description} must be one of "
            f"{sorted(allowed)}. Found '{value}'."
        )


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


# ---------------------------------------------------------------------
# TABLE CONTRACT VALIDATION
# ---------------------------------------------------------------------

def validate_columns(columns, table_name):
    if not isinstance(columns, list) or not columns:
        raise ValueError(
            "columns must be a non-empty YAML list."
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

        for field in (
            "source_type",
            "target_type",
            "source_nullable",
            "target_nullable",
            "transformation",
        ):
            if field not in column:
                raise ValueError(
                    f"Column '{name}' is missing "
                    f"required field '{field}'."
                )

        for field in (
            "source_nullable",
            "target_nullable",
        ):
            require_boolean(
                column[field],
                f"Column '{name}'.{field}",
            )

        for field in (
            "source_type",
            "target_type",
            "transformation",
        ):
            require_non_empty_string(
                column[field],
                f"Column '{name}'.{field}",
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

                if (
                    not isinstance(value, int)
                    or isinstance(value, bool)
                ):
                    raise ValueError(
                        f"Column '{name}': '{field}' "
                        "must be an integer."
                    )

                if value < 0:
                    raise ValueError(
                        f"Column '{name}': '{field}' "
                        "cannot be negative."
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

    if (
        not isinstance(primary_key_columns, list)
        or not primary_key_columns
    ):
        raise ValueError(
            "Primary key must contain at least one column."
        )

    for column in primary_key_columns:
        require_non_empty_string(
            column,
            "Primary key column",
        )

    if len(primary_key_columns) != len(set(primary_key_columns)):
        raise ValueError(
            "Primary key contains duplicate columns."
        )

    for column in primary_key_columns:
        if column not in column_names:
            raise ValueError(
                f"Primary key references undefined "
                f"column '{column}'."
            )

    foreign_keys = constraints.get("foreign_keys")

    if not isinstance(foreign_keys, list):
        raise ValueError(
            "foreign_keys must be a YAML list."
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

        if (
            not isinstance(source_columns, list)
            or not source_columns
        ):
            raise ValueError(
                f"Foreign key '{name}' must contain "
                "source columns."
            )

        for column in source_columns:
            require_non_empty_string(
                column,
                f"Foreign key '{name}' source column",
            )

        if len(source_columns) != len(set(source_columns)):
            raise ValueError(
                f"Foreign key '{name}' contains "
                "duplicate source columns."
            )

        for column in source_columns:
            if column not in column_names:
                raise ValueError(
                    f"Foreign key '{name}' references "
                    f"undefined source column '{column}'."
                )

        reference = foreign_key.get("references")

        require_mapping(
            reference,
            f"Foreign key '{name}' references",
        )

        for field in ("schema", "table"):
            require_non_empty_string(
                reference.get(field),
                f"Foreign key '{name}' reference {field}",
            )

        referenced_columns = reference.get("columns")

        if (
            not isinstance(referenced_columns, list)
            or not referenced_columns
        ):
            raise ValueError(
                f"Foreign key '{name}' must contain "
                "referenced columns."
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

    for section in (
        "unique_constraints",
        "check_constraints",
    ):
        value = constraints.get(section)

        if not isinstance(value, list):
            raise ValueError(
                f"{section} must be a YAML list."
            )

    return foreign_keys


def validate_defaults(defaults, column_names):
    if not isinstance(defaults, list):
        raise ValueError(
            "defaults must be a YAML list."
        )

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
# LOAD AND VALIDATE INDIVIDUAL CONTRACTS
# ---------------------------------------------------------------------

def load_contract(file_path):
    with file_path.open(
        "r",
        encoding="utf-8-sig",
    ) as file:
        contract = yaml.safe_load(file)

    require_mapping(contract, "Contract root")

    missing_sections = (
        REQUIRED_SECTIONS - set(contract.keys())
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
        "primary_key": (
            contract["constraints"]["primary_key"]["columns"]
        ),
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
                    f"{table_name}.{name}: expected referenced "
                    f"schema '{EXPECTED_TARGET['schema']}', "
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
# MIGRATION CONFIGURATION LOADING
# ---------------------------------------------------------------------

def load_migration_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"Migration configuration not found: {CONFIG_FILE}"
        )

    with CONFIG_FILE.open(
        "r",
        encoding="utf-8-sig",
    ) as file:
        config = yaml.safe_load(file)

    require_mapping(
        config,
        "Migration configuration root",
    )

    return config


# ---------------------------------------------------------------------
# PROJECT AND MIGRATION VALIDATION
# ---------------------------------------------------------------------

def validate_project_config(config):
    errors = []

    try:
        project = config.get("project")

        require_mapping(project, "project")

        for field in (
            "name",
            "organization",
            "version",
        ):
            require_non_empty_string(
                project.get(field),
                f"project.{field}",
            )

    except ValueError as exc:
        errors.append(str(exc))

    try:
        migration = config.get("migration")

        require_mapping(migration, "migration")

        for field in (
            "name",
            "description",
            "status",
            "mode",
            "strategy",
        ):
            require_non_empty_string(
                migration.get(field),
                f"migration.{field}",
            )

        require_allowed_value(
            migration["status"],
            {"draft", "approved", "active", "completed"},
            "migration.status",
        )

        # Only offline full-load migration is implemented
        # in the current project phase.

        require_allowed_value(
            migration["mode"],
            {"offline"},
            "migration.mode",
        )

        require_allowed_value(
            migration["strategy"],
            {"full_load"},
            "migration.strategy",
        )

    except ValueError as exc:
        errors.append(str(exc))

    return errors


# ---------------------------------------------------------------------
# SOURCE AND TARGET VALIDATION
# ---------------------------------------------------------------------


def validate_source_target_config(config):
    errors = []

    source = config.get("source")
    target = config.get("target")

    # Validate source configuration.
    try:
        require_mapping(
            source,
            "configuration.source",
        )

        for field, expected_value in EXPECTED_SOURCE.items():
            actual_value = source.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"configuration.source.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        require_non_empty_string(
            source.get("linked_service"),
            "configuration.source.linked_service",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Validate target configuration.
    try:
        require_mapping(
            target,
            "configuration.target",
        )

        for field, expected_value in EXPECTED_TARGET.items():
            actual_value = target.get(field)

            if actual_value != expected_value:
                raise ValueError(
                    f"configuration.target.{field}: expected "
                    f"'{expected_value}', found '{actual_value}'."
                )

        require_non_empty_string(
            target.get("linked_service"),
            "configuration.target.linked_service",
        )

    except ValueError as exc:
        errors.append(str(exc))

    # Validate offline source consistency requirements.
    try:
        require_mapping(
            source,
            "configuration.source",
        )

        consistency = source.get("consistency")

        require_mapping(
            consistency,
            "configuration.source.consistency",
        )

        require_allowed_value(
            consistency.get("strategy"),
            {"frozen_snapshot"},
            "source.consistency.strategy",
        )

        require_boolean(
            consistency.get("require_write_freeze"),
            "source.consistency.require_write_freeze",
        )

        if consistency["require_write_freeze"] is not True:
            raise ValueError(
                "Offline migration requires "
                "source.consistency.require_write_freeze "
                "to be true."
            )

    except ValueError as exc:
        errors.append(str(exc))

    return errors



# ---------------------------------------------------------------------
# EXECUTION CONFIGURATION VALIDATION
# ---------------------------------------------------------------------

def validate_execution_settings(config):
    errors = []

    try:
        execution = config.get("execution")

        require_mapping(execution, "execution")

        require_allowed_value(
            execution.get("orchestration"),
            {"metadata_driven"},
            "execution.orchestration",
        )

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

        if execution["prevent_concurrent_runs"] is not True:
            raise ValueError(
                "execution.prevent_concurrent_runs must be true "
                "for the current migration design."
            )

    except ValueError as exc:
        errors.append(str(exc))

    return errors


# ---------------------------------------------------------------------
# LOAD AND DELETION POLICY VALIDATION
# ---------------------------------------------------------------------

def validate_load_settings(config, contracts):
    errors = []

    try:
        load = config.get("load")

        require_mapping(load, "load")

        # Initial load

        initial = load.get("initial")

        require_mapping(
            initial,
            "load.initial",
        )

        require_allowed_value(
            initial.get("strategy"),
            {"full_load"},
            "load.initial.strategy",
        )

        require_boolean(
            initial.get("enabled"),
            "load.initial.enabled",
        )

        if initial["enabled"] is not True:
            raise ValueError(
                "load.initial.enabled must be true "
                "for the current migration."
            )

        # Incremental load

        incremental = load.get("incremental")

        require_mapping(
            incremental,
            "load.incremental",
        )

        require_allowed_value(
            incremental.get("strategy"),
            {"watermark"},
            "load.incremental.strategy",
        )

        require_boolean(
            incremental.get("enabled"),
            "load.incremental.enabled",
        )

        if incremental["enabled"]:
            watermark_column = incremental.get(
                "watermark_column"
            )

            require_non_empty_string(
                watermark_column,
                "load.incremental.watermark_column",
            )

            for table_name, contract in contracts.items():
                if watermark_column not in contract["columns"]:
                    raise ValueError(
                        f"Incremental watermark column "
                        f"'{watermark_column}' does not exist "
                        f"in table '{table_name}'."
                    )

        # Deletion reconciliation

        deletion = load.get("deletion")

        require_mapping(
            deletion,
            "load.deletion",
        )

        require_allowed_value(
            deletion.get("strategy"),
            {"reconcile"},
            "load.deletion.strategy",
        )

        require_boolean(
            deletion.get("enabled"),
            "load.deletion.enabled",
        )

        if deletion["enabled"] is not True:
            raise ValueError(
                "Deletion reconciliation must remain enabled "
                "for the current migration policy."
            )

        source_soft_delete = deletion.get(
            "source_soft_delete"
        )

        require_mapping(
            source_soft_delete,
            "load.deletion.source_soft_delete",
        )

        require_boolean(
            source_soft_delete.get("enabled"),
            "source_soft_delete.enabled",
        )

        if source_soft_delete["enabled"] is not True:
            raise ValueError(
                "Source soft-delete preservation must be enabled."
            )

        flag_column = source_soft_delete.get("flag_column")
        timestamp_column = source_soft_delete.get(
            "timestamp_column"
        )

        require_non_empty_string(
            flag_column,
            "source_soft_delete.flag_column",
        )

        require_non_empty_string(
            timestamp_column,
            "source_soft_delete.timestamp_column",
        )

        # Ensure both soft-delete columns exist in every contract.

        for table_name, contract in contracts.items():
            missing_columns = {
                flag_column,
                timestamp_column,
            } - contract["columns"]

            if missing_columns:
                raise ValueError(
                    f"Table '{table_name}' is missing "
                    "soft-delete columns: "
                    + ", ".join(sorted(missing_columns))
                )

        missing_from_source = deletion.get(
            "missing_from_source"
        )

        require_mapping(
            missing_from_source,
            "load.deletion.missing_from_source",
        )

        require_allowed_value(
            missing_from_source.get("action"),
            {"retain_and_report"},
            "load.deletion.missing_from_source.action",
        )

    except ValueError as exc:
        errors.append(str(exc))

    return errors


# ---------------------------------------------------------------------
# STAGING AND PROMOTION VALIDATION
# ---------------------------------------------------------------------

def validate_staging_promotion(config):
    errors = []

    try:
        staging = config.get("staging")

        require_mapping(
            staging,
            "staging",
        )

        require_boolean(
            staging.get("enabled"),
            "staging.enabled",
        )

        if staging["enabled"] is not True:
            raise ValueError(
                "staging.enabled must be true "
                "for the current migration design."
            )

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

    try:
        promotion = config.get("promotion")

        require_mapping(
            promotion,
            "promotion",
        )

        require_allowed_value(
            promotion.get("strategy"),
            {"transactional_upsert"},
            "promotion.strategy",
        )

        require_boolean(
            promotion.get("validate_before_promotion"),
            "promotion.validate_before_promotion",
        )

        require_boolean(
            promotion.get("retry_safe"),
            "promotion.retry_safe",
        )

        if promotion["validate_before_promotion"] is not True:
            raise ValueError(
                "promotion.validate_before_promotion must be true."
            )

        if promotion["retry_safe"] is not True:
            raise ValueError(
                "promotion.retry_safe must be true."
            )

    except ValueError as exc:
        errors.append(str(exc))

    return errors


# ---------------------------------------------------------------------
# TABLE EXECUTION CONFIGURATION VALIDATION
# ---------------------------------------------------------------------

def validate_table_execution_config(config, contracts):
    errors = []

    table_entries = config.get("tables")

    if (
        not isinstance(table_entries, list)
        or not table_entries
    ):
        return [
            "configuration.tables must be a non-empty YAML list."
        ]

    configured_tables = {}
    execution_orders = {}

    for index, entry in enumerate(table_entries):
        description = f"tables[{index}]"

        try:
            require_mapping(
                entry,
                description,
            )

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
                    f"Duplicate table configuration "
                    f"for '{name}'."
                )

            expected_contract_path = (
                f"tables/{name}.yaml"
            )

            if contract_path != expected_contract_path:
                raise ValueError(
                    f"Table '{name}': expected contract path "
                    f"'{expected_contract_path}', "
                    f"found '{contract_path}'."
                )

            if name not in contracts:
                raise ValueError(
                    f"Table '{name}' has no successfully "
                    "loaded contract."
                )

            execution_order = entry.get(
                "execution_order"
            )

            require_positive_integer(
                execution_order,
                f"Table '{name}'.execution_order",
            )

            if execution_order in execution_orders:
                raise ValueError(
                    f"Duplicate execution_order "
                    f"{execution_order}: tables "
                    f"'{execution_orders[execution_order]}' "
                    f"and '{name}'."
                )

            configured_tables[name] = {
                "enabled": enabled,
                "execution_order": execution_order,
            }

            execution_orders[execution_order] = name

        except ValueError as exc:
            errors.append(str(exc))

    # Every contract must be represented in the configuration.

    missing_tables = (
        set(contracts) - set(configured_tables)
    )

    for name in sorted(missing_tables):
        errors.append(
            f"Contract '{name}' is missing "
            "from migration_config.yaml."
        )

    # No configured table may exist without a valid contract.

    unexpected_tables = (
        set(configured_tables) - set(contracts)
    )

    for name in sorted(unexpected_tables):
        errors.append(
            f"Configured table '{name}' has no valid "
            "table contract."
        )

    enabled_tables = {
        name: details
        for name, details in configured_tables.items()
        if details["enabled"]
    }

    # Enabled tables must have a continuous execution sequence.

    enabled_orders = sorted(
        details["execution_order"]
        for details in enabled_tables.values()
    )

    expected_orders = list(
        range(1, len(enabled_tables) + 1)
    )

    if enabled_orders != expected_orders:
        errors.append(
            "Enabled table execution_order values must form "
            "a continuous sequence starting at 1. "
            f"Expected {expected_orders}, "
            f"found {enabled_orders}."
        )

    # Validate foreign-key dependency execution order.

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
                    f"{table_name}.{foreign_key['name']}: "
                    f"referenced parent table '{parent_table}' "
                    "is disabled, but the child table is enabled."
                )
                continue

            parent_order = parent_details["execution_order"]

            if parent_order >= child_order:
                errors.append(
                    f"Dependency order violation: parent table "
                    f"'{parent_table}' (order {parent_order}) "
                    f"must execute before child table "
                    f"'{table_name}' (order {child_order})."
                )

    if not errors:
        ordered_tables = sorted(
            enabled_tables.items(),
            key=lambda item: item[1]["execution_order"],
        )

        print("[PASS] Table contract references")
        print("[PASS] Table execution configuration")
        print("[PASS] Execution order uniqueness and continuity")
        print("[PASS] Foreign-key dependency execution order")

        print("Configured execution sequence:")

        for table_name, details in ordered_tables:
            print(
                f"  {details['execution_order']}. {table_name}"
            )

    return errors


# ---------------------------------------------------------------------
# COMPLETE MIGRATION CONFIGURATION VALIDATION
# ---------------------------------------------------------------------

def validate_execution_config(config, contracts):
    errors = []

    validation_steps = [
        (
            "Project and migration configuration",
            validate_project_config,
        ),
        (
            "Source and target configuration",
            validate_source_target_config,
        ),
        (
            "Execution settings",
            validate_execution_settings,
        ),
    ]

    for description, validator in validation_steps:
        step_errors = validator(config)

        if step_errors:
            errors.extend(step_errors)
        else:
            print(f"[PASS] {description}")

    load_errors = validate_load_settings(
        config,
        contracts,
    )

    if load_errors:
        errors.extend(load_errors)
    else:
        print("[PASS] Load and deletion policies")

    staging_errors = validate_staging_promotion(
        config,
    )

    if staging_errors:
        errors.extend(staging_errors)
    else:
        print("[PASS] Staging and promotion configuration")

    table_errors = validate_table_execution_config(
        config,
        contracts,
    )

    errors.extend(table_errors)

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
        print(
            f"[FAIL] Contracts directory not found: {TABLES_DIR}"
        )
        return 1

    # Load and validate individual contracts.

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
            print(
                f"[FAIL] {filename} - {exc}"
            )
            failed = True

    # Check for unexpected YAML files.

    actual_files = {
        path.name
        for path in TABLES_DIR.glob("*.yaml")
    }

    expected_file_set = set(EXPECTED_FILES)

    unexpected_files = (
        actual_files - expected_file_set
    )

    for filename in sorted(unexpected_files):
        print(
            f"[WARN] Unexpected YAML file in tables "
            f"directory: {filename}"
        )

    # Cross-table relationship validation.

    if len(contracts) == len(EXPECTED_FILES):
        dependency_errors = validate_dependencies(
            contracts
        )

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
            "[SKIP] Cross-table dependency validation: "
            "not all contracts loaded successfully."
        )

    # Migration configuration validation.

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
                    print(
                        f"[FAIL] Configuration validation - {error}"
                    )

        except Exception as exc:
            print(
                f"[FAIL] Migration configuration - {exc}"
            )
            failed = True

    else:
        print(
            "[SKIP] Migration configuration validation: "
            "not all contracts loaded successfully."
        )

    print("-" * 70)

    if failed:
        print(
            "RESULT: FAILED - Fix the reported contract issues."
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
