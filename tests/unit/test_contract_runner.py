
"""
Unit tests for cross-table contract validation.

Purpose:
    Verify that cross-table validation detects invalid foreign-key
    relationships between otherwise valid table contracts.

Test coverage:
    1. All eight valid contracts pass cross-table validation.
    2. Missing referenced table is rejected.
    3. Missing referenced column is rejected.
    4. Incorrect referenced primary key is rejected.
    5. Incompatible foreign-key data types are rejected.
"""

from copy import deepcopy
from pathlib import Path

from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.contract_runner import (
    validate_cross_table_references,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_DIRECTORY = PROJECT_ROOT / "contracts" / "tables"


def load_all_contracts() -> dict:
    """Load all YAML contracts into a table-name dictionary."""

    contracts = {}

    for contract_file in sorted(CONTRACTS_DIRECTORY.glob("*.yaml")):
        contract = load_contract(contract_file)
        table_name = contract["table"]["name"]
        contracts[table_name] = contract

    return contracts


def test_all_valid_contracts_have_valid_relationships():
    """All eight TPC-H contracts should have valid relationships."""

    contracts = load_all_contracts()

    errors = validate_cross_table_references(contracts)

    assert errors == []


def test_missing_referenced_table_is_rejected():
    """A foreign key referencing a missing contract should fail."""

    contracts = deepcopy(load_all_contracts())

    contracts["nation"]["table"]["foreign_keys"][0]["references"][
        "table"
    ] = "missing_region"

    errors = validate_cross_table_references(contracts)

    assert any("does not have a contract" in error for error in errors)


def test_missing_referenced_column_is_rejected():
    """A foreign key referencing a missing column should fail."""

    contracts = deepcopy(load_all_contracts())

    contracts["nation"]["table"]["foreign_keys"][0]["references"][
        "columns"
    ] = ["missing_region_key"]

    errors = validate_cross_table_references(contracts)

    assert any("Referenced columns do not exist" in error for error in errors)


def test_incorrect_referenced_primary_key_is_rejected():
    """A foreign key must reference the complete target primary key."""

    contracts = deepcopy(load_all_contracts())

    contracts["nation"]["table"]["foreign_keys"][0]["references"][
        "columns"
    ] = ["r_name"]

    errors = validate_cross_table_references(contracts)

    assert any(
        "do not match the primary key" in error
        for error in errors
    )


def test_incompatible_foreign_key_data_types_are_rejected():
    """Local and referenced foreign-key column definitions must match."""

    contracts = deepcopy(load_all_contracts())

    contracts["nation"]["table"]["columns"][2]["data_type"] = "varchar"
    contracts["nation"]["table"]["columns"][2]["length"] = 20

    errors = validate_cross_table_references(contracts)

    assert any("is incompatible with" in error for error in errors)
