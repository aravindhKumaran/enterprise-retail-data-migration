
"""Unit tests for raw staging table schema validation."""

from retail_migration.loading.schema_validator import (
    STAGING_METADATA_COLUMNS,
    validate_staging_columns,
)


REGION_CONTRACT_COLUMNS = [
    {"name": "r_regionkey"},
    {"name": "r_name"},
    {"name": "r_comment"},
]


def build_valid_database_columns() -> dict:
    """Build metadata representing a correctly structured region stage table."""

    columns = {
        column["name"]: {
            "data_type": "text",
            "nullable": True,
        }
        for column in REGION_CONTRACT_COLUMNS
    }

    columns.update(
        {
            column_name: {
                "data_type": definition["data_type"],
                "nullable": definition["nullable"],
            }
            for column_name, definition in STAGING_METADATA_COLUMNS.items()
        }
    )

    return columns


def test_valid_staging_columns_return_no_errors():
    database_columns = build_valid_database_columns()

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert errors == []


def test_missing_source_column_is_reported():
    database_columns = build_valid_database_columns()
    del database_columns["r_name"]

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "r_name" in errors[0]
    assert "missing" in errors[0].lower()


def test_unexpected_column_is_reported():
    database_columns = build_valid_database_columns()
    database_columns["unexpected_column"] = {
        "data_type": "text",
        "nullable": True,
    }

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "unexpected_column" in errors[0]


def test_incorrect_source_column_type_is_reported():
    database_columns = build_valid_database_columns()
    database_columns["r_regionkey"]["data_type"] = "integer"

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "r_regionkey" in errors[0]
    assert "Expected type 'text'" in errors[0]


def test_incorrect_source_column_nullability_is_reported():
    database_columns = build_valid_database_columns()
    database_columns["r_name"]["nullable"] = False

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "r_name" in errors[0]
    assert "nullable=True" in errors[0]


def test_incorrect_metadata_column_type_is_reported():
    database_columns = build_valid_database_columns()
    database_columns["migration_run_id"]["data_type"] = "text"

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "migration_run_id" in errors[0]
    assert "uuid" in errors[0]


def test_incorrect_metadata_column_nullability_is_reported():
    database_columns = build_valid_database_columns()
    database_columns["raw_record"]["nullable"] = True

    errors = validate_staging_columns(
        "region_stage",
        REGION_CONTRACT_COLUMNS,
        database_columns,
    )

    assert len(errors) == 1
    assert "raw_record" in errors[0]
    assert "nullable=False" in errors[0]
