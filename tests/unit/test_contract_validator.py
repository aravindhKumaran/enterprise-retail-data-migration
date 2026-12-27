
"""
Unit tests for individual table contract validation.

Purpose:
    Verify that contract_validator.py accepts valid contracts
    and rejects invalid contract definitions.

Test coverage:
    1. Valid region contract.
    2. Invalid primary-key column.
    3. Invalid foreign-key local column.
    4. Unsupported source format.
    5. Unsupported load strategy.

These tests do not require a PostgreSQL connection.
"""

from copy import deepcopy
from pathlib import Path

import pytest

from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.contract_validator import validate_contract


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_DIRECTORY = PROJECT_ROOT / "contracts" / "tables"


def load_region_contract() -> dict:
    """Load the valid region contract for testing."""

    return load_contract(CONTRACTS_DIRECTORY / "region.yaml")


def load_nation_contract() -> dict:
    """Load the valid nation contract for testing."""

    return load_contract(CONTRACTS_DIRECTORY / "nation.yaml")


def test_valid_region_contract():
    """A correctly defined region contract should pass validation."""

    contract = load_region_contract()

    validate_contract(contract)


def test_invalid_primary_key_column():
    """An undefined primary-key column should be rejected."""

    contract = load_region_contract()

    contract["table"]["primary_key"] = ["invalid_region_key"]

    with pytest.raises(ValueError):
        validate_contract(contract)


def test_invalid_foreign_key_local_column():
    """An undefined local foreign-key column should be rejected."""

    contract = load_nation_contract()

    contract["table"]["foreign_keys"][0]["columns"] = [
        "invalid_region_key"
    ]

    with pytest.raises(ValueError):
        validate_contract(contract)


def test_unsupported_source_format():
    """An unsupported source format should be rejected."""

    contract = load_region_contract()

    contract["table"]["source"]["format"] = "unsupported_format"

    with pytest.raises(ValueError):
        validate_contract(contract)


def test_unsupported_load_strategy():
    """An unsupported load strategy should be rejected."""

    contract = load_region_contract()

    contract["table"]["load"]["strategy"] = "unsupported_strategy"

    with pytest.raises(ValueError):
        validate_contract(contract)
