
"""
Integration tests for end-to-end contract validation.

Purpose:
    Verify that contract loading, individual validation,
    cross-table validation, and PostgreSQL schema validation
    work together against the actual retail_legacy database.

Test coverage:
    1. All eight table contracts load successfully.
    2. All individual contracts are valid.
    3. All cross-table relationships are valid.
    4. All PostgreSQL table schemas match their contracts.

These tests connect to PostgreSQL but perform read-only checks.
"""

from pathlib import Path

import pytest

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.contract_runner import (
    validate_cross_table_references,
)
from retail_migration.loading.contract_validator import validate_contract
from retail_migration.loading.schema_validator import (
    validate_database_schema,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_DIRECTORY = PROJECT_ROOT / "contracts" / "tables"


@pytest.fixture(scope="module")
def contracts() -> dict:
    """Load all table contracts for integration tests."""

    loaded_contracts = {}

    for contract_file in sorted(CONTRACTS_DIRECTORY.glob("*.yaml")):
        contract = load_contract(contract_file)
        table_name = contract["table"]["name"]
        loaded_contracts[table_name] = contract

    return loaded_contracts


@pytest.fixture(scope="module")
def database_connection():
    """Provide one PostgreSQL connection for this test module."""

    with get_connection() as connection:
        yield connection


def test_all_eight_contracts_are_loaded(contracts):
    """All eight expected TPC-H table contracts should load."""

    expected_tables = {
        "region",
        "nation",
        "supplier",
        "customer",
        "part",
        "partsupp",
        "orders",
        "lineitem",
    }

    assert set(contracts.keys()) == expected_tables


def test_all_individual_contracts_are_valid(contracts):
    """Every loaded contract should pass individual validation."""

    for contract in contracts.values():
        validate_contract(contract)


def test_all_cross_table_relationships_are_valid(contracts):
    """All foreign-key references should match their target contracts."""

    errors = validate_cross_table_references(contracts)

    assert errors == []


def test_all_postgresql_schemas_match_contracts(
    contracts,
    database_connection,
):
    """Every PostgreSQL table should match its YAML contract."""

    current_database = database_connection.execute(
        "SELECT current_database()"
    ).fetchone()[0]

    expected_database = {
        contract["table"]["target"]["database"]
        for contract in contracts.values()
    }

    assert expected_database == {"retail_legacy"}
    assert current_database == "retail_legacy"

    result = validate_database_schema(
        contracts,
        database_connection,
    )

    assert result is True
