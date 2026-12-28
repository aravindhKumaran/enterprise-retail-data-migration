
"""
Unit tests for PostgreSQL schema validation.

Purpose:
    Verify that schema_validator.py correctly compares contract
    definitions with PostgreSQL column and constraint metadata.

Test coverage:
    1. Matching column definitions pass.
    2. Missing columns are detected.
    3. Incorrect data types are detected.
    4. Incorrect character lengths are detected.
    5. Nullability mismatches are detected.
    6. Primary-key mismatches are detected.
    7. Foreign-key mismatches are detected.

These tests use mocked metadata and do not modify PostgreSQL.
"""

from retail_migration.loading.schema_validator import (
    validate_columns,
    validate_primary_key,
    validate_foreign_keys,
)


def get_valid_region_columns() -> list[dict]:
    """Return the expected region contract columns."""

    return [
        {
            "name": "r_regionkey",
            "data_type": "integer",
            "nullable": False,
        },
        {
            "name": "r_name",
            "data_type": "char",
            "length": 25,
            "nullable": False,
        },
        {
            "name": "r_comment",
            "data_type": "varchar",
            "length": 152,
            "nullable": True,
        },
    ]


def get_matching_database_columns() -> dict:
    """Return simulated PostgreSQL column metadata."""

    return {
        "r_regionkey": {
            "data_type": "integer",
            "length": None,
            "precision": 32,
            "scale": 0,
            "nullable": False,
        },
        "r_name": {
            "data_type": "character",
            "length": 25,
            "precision": None,
            "scale": None,
            "nullable": False,
        },
        "r_comment": {
            "data_type": "character varying",
            "length": 152,
            "precision": None,
            "scale": None,
            "nullable": True,
        },
    }


def test_matching_columns_pass():
    """Matching contract and database columns should pass."""

    errors = validate_columns(
        "region",
        get_valid_region_columns(),
        get_matching_database_columns(),
    )

    assert errors == []


def test_missing_column_is_detected():
    """A contract column missing from PostgreSQL should fail."""

    database_columns = get_matching_database_columns()
    database_columns.pop("r_comment")

    errors = validate_columns(
        "region",
        get_valid_region_columns(),
        database_columns,
    )

    assert any("is missing in PostgreSQL" in error for error in errors)


def test_incorrect_data_type_is_detected():
    """An incorrect PostgreSQL data type should fail."""

    database_columns = get_matching_database_columns()
    database_columns["r_name"]["data_type"] = "character varying"

    errors = validate_columns(
        "region",
        get_valid_region_columns(),
        database_columns,
    )

    assert any("Expected type" in error for error in errors)


def test_incorrect_character_length_is_detected():
    """An incorrect PostgreSQL character length should fail."""

    database_columns = get_matching_database_columns()
    database_columns["r_name"]["length"] = 50

    errors = validate_columns(
        "region",
        get_valid_region_columns(),
        database_columns,
    )

    assert any("Expected length 25" in error for error in errors)


def test_nullability_mismatch_is_detected():
    """A nullable mismatch should fail."""

    database_columns = get_matching_database_columns()
    database_columns["r_comment"]["nullable"] = False

    errors = validate_columns(
        "region",
        get_valid_region_columns(),
        database_columns,
    )

    assert any("Expected nullable=True" in error for error in errors)


def test_matching_primary_key_passes():
    """Matching primary-key definitions should pass."""

    errors = validate_primary_key(
        "region",
        ["r_regionkey"],
        ["r_regionkey"],
    )

    assert errors == []


def test_primary_key_mismatch_is_detected():
    """Different primary-key definitions should fail."""

    errors = validate_primary_key(
        "region",
        ["r_regionkey"],
        ["r_name"],
    )

    assert any("Primary-key mismatch" in error for error in errors)


def test_matching_foreign_key_passes():
    """Matching foreign-key definitions should pass."""

    contract_foreign_keys = [
        {
            "name": "fk_nation_region",
            "columns": ["n_regionkey"],
            "references": {
                "table": "region",
                "columns": ["r_regionkey"],
            },
        }
    ]

    database_foreign_keys = {
        "fk_nation_region": {
            "columns": ["n_regionkey"],
            "referenced_table": "region",
            "referenced_columns": ["r_regionkey"],
        }
    }

    errors = validate_foreign_keys(
        "nation",
        contract_foreign_keys,
        database_foreign_keys,
    )

    assert errors == []


def test_foreign_key_mismatch_is_detected():
    """An incorrect referenced table should fail."""

    contract_foreign_keys = [
        {
            "name": "fk_nation_region",
            "columns": ["n_regionkey"],
            "references": {
                "table": "region",
                "columns": ["r_regionkey"],
            },
        }
    ]

    database_foreign_keys = {
        "fk_nation_region": {
            "columns": ["n_regionkey"],
            "referenced_table": "nation",
            "referenced_columns": ["n_regionkey"],
        }
    }

    errors = validate_foreign_keys(
        "nation",
        contract_foreign_keys,
        database_foreign_keys,
    )

    assert any("Referenced table mismatch" in error for error in errors)
