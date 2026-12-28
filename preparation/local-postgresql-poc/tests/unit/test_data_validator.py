
"""Unit tests for staged data validation."""

import pytest

from retail_migration.loading.data_validator import (
    validate_data_type,
    validate_empty,
    validate_not_null,
    validate_record,
)


def test_validate_not_null_rejects_none():
    error = validate_not_null(None, "r_regionkey")

    assert error == "Column 'r_regionkey' cannot be NULL."


def test_validate_not_null_accepts_value():
    error = validate_not_null("0", "r_regionkey")

    assert error is None


@pytest.mark.parametrize(
    "value",
    ["0", "1", "25", "-10"],
)
def test_validate_integer_accepts_valid_values(value):
    column = {
        "name": "r_regionkey",
        "data_type": "integer",
    }

    assert validate_data_type(value, column) is None


def test_validate_integer_rejects_invalid_value():
    column = {
        "name": "r_regionkey",
        "data_type": "integer",
    }

    error = validate_data_type("ABC", column)

    assert error is not None


def test_validate_varchar_rejects_excessive_length():
    column = {
        "name": "r_comment",
        "data_type": "varchar",
        "length": 5,
    }

    error = validate_data_type("TOO LONG", column)

    assert error is not None


def test_validate_record_accepts_valid_record():
    columns = [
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

    record = {
        "r_regionkey": "0",
        "r_name": "AFRICA",
        "r_comment": "Some comment",
    }

    errors = validate_record(record, columns)

    assert errors == []


def test_validate_record_collects_multiple_errors():
    columns = [
        {
            "name": "r_regionkey",
            "data_type": "integer",
            "nullable": False,
        },
        {
            "name": "r_name",
            "data_type": "char",
            "length": 5,
            "nullable": False,
        },
    ]

    record = {
        "r_regionkey": None,
        "r_name": "AFRICA",
    }

    errors = validate_record(record, columns)

    assert len(errors) == 2


@pytest.mark.parametrize(
    ("data_type", "value"),
    [
        ("smallint", "-32768"),
        ("smallint", "32767"),
        ("integer", "-2147483648"),
        ("integer", "2147483647"),
        ("bigint", "-9223372036854775808"),
        ("bigint", "9223372036854775807"),
    ],
)
def test_validate_integer_accepts_boundary_values(data_type, value):
    column = {
        "name": "test_column",
        "data_type": data_type,
    }

    assert validate_data_type(value, column) is None


@pytest.mark.parametrize(
    ("data_type", "value"),
    [
        ("smallint", "32768"),
        ("smallint", "-32769"),
        ("integer", "2147483648"),
        ("integer", "-2147483649"),
        ("bigint", "9223372036854775808"),
        ("bigint", "-9223372036854775809"),
    ],
)
def test_validate_integer_rejects_out_of_range_values(data_type, value):
    column = {
        "name": "test_column",
        "data_type": data_type,
    }

    error = validate_data_type(value, column)

    assert error is not None
    
    
@pytest.mark.parametrize(
    "value",
    [
        "12345.67",
        "9999999999999.99",
        "0.01",
        "0",
        "-12345.67",
    ],
)
def test_validate_numeric_accepts_valid_values(value):
    column = {
        "name": "amount",
        "data_type": "numeric",
        "precision": 15,
        "scale": 2,
    }

    assert validate_data_type(value, column) is None


@pytest.mark.parametrize(
    "value",
    [
        "10000000000000.00",
        "123.456",
        "99999999999999.99",
    ],
)
def test_validate_numeric_rejects_invalid_values(value):
    column = {
        "name": "amount",
        "data_type": "numeric",
        "precision": 15,
        "scale": 2,
    }

    error = validate_data_type(value, column)

    assert error is not None
    

@pytest.mark.parametrize(
    "value",
    [
        "100",
        "100.00",
        "1E+2",
        "1.234E+2",
        "123.45",
        "123.4500",
        "0.01",
    ],
)
def test_validate_numeric_accepts_equivalent_representations(value):
    column = {
        "name": "amount",
        "data_type": "numeric",
        "precision": 15,
        "scale": 2,
    }

    assert validate_data_type(value, column) is None


@pytest.mark.parametrize(
    "value",
    [
        "123.456",
        "10000000000000.00",
    ],
)
def test_validate_numeric_rejects_excessive_precision_or_scale(value):
    column = {
        "name": "amount",
        "data_type": "numeric",
        "precision": 15,
        "scale": 2,
    }

    assert validate_data_type(value, column) is not None
    
def test_validate_empty_accepts_empty_when_allowed():
    column = {"name": "r_comment", "allow_empty": True}

    assert validate_empty("", column) is None


def test_validate_empty_rejects_empty_when_not_allowed():
    column = {"name": "r_name", "allow_empty": False}

    error = validate_empty("", column)

    assert error == "Column 'r_name' cannot be empty."


def test_validate_empty_defaults_to_allowed():
    column = {"name": "r_comment"}

    assert validate_empty("", column) is None


def test_validate_empty_accepts_none():
    column = {"name": "r_name", "allow_empty": False}

    assert validate_empty(None, column) is None


def test_validate_empty_accepts_whitespace():
    column = {"name": "r_name", "allow_empty": False}

    assert validate_empty("   ", column) is None
    
    
def test_validate_record_detects_missing_column():
    columns = [
        {"name": "r_regionkey", "data_type": "integer", "nullable": False},
        {"name": "r_name", "data_type": "char", "length": 25, "nullable": False},
    ]

    record = {
        "r_name": "AFRICA",
    }

    errors = validate_record(record, columns)

    assert errors == [
        "Column 'r_regionkey' is missing from the record."
    ]


def test_validate_record_distinguishes_missing_column_from_null():
    columns = [
        {"name": "r_regionkey", "data_type": "integer", "nullable": False},
        {"name": "r_name", "data_type": "char", "length": 25, "nullable": False},
    ]

    record = {
        "r_regionkey": None,
    }

    errors = validate_record(record, columns)

    assert errors == [
        "Column 'r_regionkey' cannot be NULL.",
        "Column 'r_name' is missing from the record.",
    ]