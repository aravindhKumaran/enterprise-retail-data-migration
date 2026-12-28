
"""Integration tests for PostgreSQL raw staging schema validation.

Purpose:
    Verify that staging schema validation works against actual
    PostgreSQL staging tables.

Test coverage:
    1. The region staging table exists and matches its expected schema.
    2. All eight staging tables match their expected schemas.

These tests connect to PostgreSQL but perform read-only checks.
"""

from pathlib import Path

import pytest

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.schema_validator import (
    validate_staging_table_schema,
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


def test_region_staging_table_matches_expected_schema(
    contracts,
    database_connection,
):
    """The region staging table should match its expected structure."""

    result = validate_staging_table_schema(
        contracts["region"],
        database_connection,
    )

    assert result is True


def test_all_eight_staging_tables_match_expected_schemas(
    contracts,
    database_connection,
):
    """Every staging table should match its corresponding contract."""

    for contract in contracts.values():
        result = validate_staging_table_schema(
            contract,
            database_connection,
        )

        assert result is True
