
"""
All-contract validation runner.

Purpose:
    Run complete pre-migration validation for all table contracts.

Validation phases:
    1. Individual YAML contract validation.
    2. Cross-table relationship validation.
    3. Actual PostgreSQL schema validation.

Design:
    This module coordinates the validation components.
    It does not modify contracts or database objects.
"""

from pathlib import Path
from typing import Any

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.contract_validator import validate_contract
from retail_migration.loading.schema_validator import validate_database_schema


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONTRACTS_DIRECTORY = PROJECT_ROOT / "contracts" / "tables"


def get_column_definition(
    columns: list[dict[str, Any]],
    column_name: str,
) -> dict[str, Any] | None:
    """Find a column definition by name."""

    for column in columns:
        if column["name"] == column_name:
            return column

    return None


def validate_cross_table_references(
    contracts: dict[str, dict[str, Any]],
) -> list[str]:
    """Validate foreign-key relationships across all contracts."""

    errors: list[str] = []

    for table_name, contract in contracts.items():
        table_definition = contract["table"]

        for foreign_key in table_definition["foreign_keys"]:
            foreign_key_name = foreign_key["name"]
            local_columns = foreign_key["columns"]
            reference = foreign_key["references"]

            referenced_table = reference["table"]
            referenced_columns = reference["columns"]

            if referenced_table not in contracts:
                errors.append(
                    f"{table_name}.{foreign_key_name}: "
                    f"Referenced table '{referenced_table}' "
                    "does not have a contract."
                )
                continue

            referenced_definition = contracts[referenced_table]["table"]

            local_column_definitions = table_definition["columns"]
            referenced_column_definitions = referenced_definition["columns"]

            missing_columns = [
                column
                for column in referenced_columns
                if get_column_definition(
                    referenced_column_definitions,
                    column,
                ) is None
            ]

            if missing_columns:
                errors.append(
                    f"{table_name}.{foreign_key_name}: "
                    f"Referenced columns do not exist in "
                    f"'{referenced_table}': {missing_columns}"
                )
                continue

            referenced_primary_key = referenced_definition["primary_key"]

            if referenced_columns != referenced_primary_key:
                errors.append(
                    f"{table_name}.{foreign_key_name}: "
                    f"Referenced columns {referenced_columns} do not "
                    f"match the primary key {referenced_primary_key} "
                    f"of table '{referenced_table}'."
                )
                continue

            for local_column, referenced_column in zip(
                local_columns,
                referenced_columns,
            ):
                local_definition = get_column_definition(
                    local_column_definitions,
                    local_column,
                )

                referenced_column_definition = get_column_definition(
                    referenced_column_definitions,
                    referenced_column,
                )

                if local_definition is None:
                    continue

                local_type_attributes = (
                    local_definition.get("data_type"),
                    local_definition.get("length"),
                    local_definition.get("precision"),
                    local_definition.get("scale"),
                )

                referenced_type_attributes = (
                    referenced_column_definition.get("data_type"),
                    referenced_column_definition.get("length"),
                    referenced_column_definition.get("precision"),
                    referenced_column_definition.get("scale"),
                )

                if local_type_attributes != referenced_type_attributes:
                    errors.append(
                        f"{table_name}.{foreign_key_name}: "
                        f"Column '{local_column}' is incompatible with "
                        f"'{referenced_table}.{referenced_column}'. "
                        f"Local definition: {local_type_attributes}; "
                        f"referenced definition: "
                        f"{referenced_type_attributes}."
                    )

    return errors


def run_contract_validation() -> bool:
    """Run all contract and PostgreSQL schema validations."""

    print("\nStarting migration contract validation...")
    print(f"Contracts directory: {CONTRACTS_DIRECTORY}\n")

    contract_files = sorted(CONTRACTS_DIRECTORY.glob("*.yaml"))

    if not contract_files:
        print("ERROR: No YAML contract files found.")
        return False

    valid_contracts: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    # Phase 1: Individual contract validation.
    print("PHASE 1: Individual contract validation")

    for contract_file in contract_files:
        try:
            contract = load_contract(contract_file)
            validate_contract(contract)

            table_name = contract["table"]["name"]

            if table_name in valid_contracts:
                errors.append(
                    f"Duplicate table contract found: {table_name}"
                )
                print(f"FAIL: {contract_file.name} - duplicate table")
                continue

            valid_contracts[table_name] = contract
            print(f"PASS: {contract_file.name}")

        except Exception as exc:
            errors.append(f"{contract_file.name}: {exc}")
            print(f"FAIL: {contract_file.name} - {exc}")

    # Stop if individual contracts are invalid.
    if errors:
        print("\nPHASE 2: SKIPPED")
        print("Cross-table validation requires valid individual contracts.")

        print("\nVALIDATION SUMMARY")
        print("------------------")
        print(f"Contract files discovered: {len(contract_files)}")
        print(f"Valid contracts loaded: {len(valid_contracts)}")
        print(f"Validation errors: {len(errors)}")
        print("\nRESULT: CONTRACT VALIDATION FAILED")

        return False

    # Phase 2: Cross-table validation.
    print("\nPHASE 2: Cross-table relationship validation")

    cross_table_errors = validate_cross_table_references(valid_contracts)

    if cross_table_errors:
        errors.extend(cross_table_errors)

        for error in cross_table_errors:
            print(f"FAIL: {error}")
    else:
        print("PASS: All cross-table relationships are valid.")

    if errors:
        print("\nPHASE 3: SKIPPED")
        print("PostgreSQL validation requires valid cross-table contracts.")
        return False

    # Phase 3: Actual PostgreSQL schema validation.
    print("\nPHASE 3: PostgreSQL schema validation")

    try:
        target_databases = {
            contract["table"]["target"]["database"]
            for contract in valid_contracts.values()
        }

        if len(target_databases) != 1:
            print(
                "FAIL: Contracts must currently target "
                "the same PostgreSQL database."
            )
            return False

        expected_database = next(iter(target_databases))

        with get_connection() as connection:
            actual_database = connection.execute(
                "SELECT current_database();"
            ).fetchone()[0]

            if actual_database != expected_database:
                print(
                    f"FAIL: Connected to database '{actual_database}', "
                    f"but contracts specify '{expected_database}'."
                )
                return False

            print(f"Connected database: {actual_database}")

            schema_valid = validate_database_schema(
                valid_contracts,
                connection,
            )

            if not schema_valid:
                return False

    except Exception as exc:
        print(f"FAIL: PostgreSQL schema validation could not complete: {exc}")
        return False

    # Final summary.
    print("\nFINAL VALIDATION SUMMARY")
    print("------------------------")
    print(f"Contract files discovered: {len(contract_files)}")
    print(f"Valid contracts loaded: {len(valid_contracts)}")
    print("Individual contract validation: PASSED")
    print("Cross-table validation: PASSED")
    print("PostgreSQL schema validation: PASSED")
    print("\nRESULT: ALL VALIDATION PHASES PASSED")

    return True


def main() -> None:
    """Execute validation and return an appropriate exit status."""

    if not run_contract_validation():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
