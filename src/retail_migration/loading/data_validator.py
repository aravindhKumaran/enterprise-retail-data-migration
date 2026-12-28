
"""Validate staged data against table contracts."""

from decimal import Decimal, InvalidOperation
from typing import Any

INTEGER_RANGES = {
    "smallint": (-32768, 32767),
    "integer": (-2147483648, 2147483647),
    "int": (-2147483648, 2147483647),
    "bigint": (-9223372036854775808, 9223372036854775807),
}


def validate_not_null(
    value: str | None,
    column_name: str,
) -> str | None:
    """Return an error when a non-nullable column has no value."""

    if value is None:
        return f"Column '{column_name}' cannot be NULL."

    return None


def validate_empty(
    value: str | None,
    column: dict[str, Any],
) -> str | None:
    """Reject empty strings when the contract does not allow them."""

    if value == "" and not column.get("allow_empty", True):
        return f"Column '{column['name']}' cannot be empty."

    return None


def validate_data_type(
    value: str | None,
    column: dict[str, Any],
) -> str | None:
    """Check whether a staged value can be represented by its contract type."""

    if value is None:
        return None

    data_type = column["data_type"].lower()
    column_name = column["name"]

    try:
        if data_type in INTEGER_RANGES:
            number = int(value)
            minimum, maximum = INTEGER_RANGES[data_type]

            if not minimum <= number <= maximum:
                return (
                    f"Column '{column_name}' value '{value}' "
                    f"is outside the valid range for '{data_type}'."
                )
                
        elif data_type in {"numeric", "decimal"}:
            number = Decimal(value)

            precision = column.get("precision")
            scale = column.get("scale")

            if not number.is_finite():
                return f"Column '{column_name}' must contain a finite number."

            if precision is not None and scale is not None:
                normalized_number = number.normalize()

                integer_digits = max(
                    normalized_number.adjusted() + 1,
                    0,
                )

                fractional_digits = max(
                    -normalized_number.as_tuple().exponent,
                    0,
                )

                if fractional_digits > scale:
                    return (
                        f"Column '{column_name}' exceeds numeric "
                        f"scale {scale}."
                    )

                if integer_digits > precision - scale:
                    return (
                        f"Column '{column_name}' exceeds numeric "
                        f"precision {precision}."
                    )

        elif data_type in {"char", "varchar", "character", "character varying"}:
            length = column.get("length")

            if length is not None and len(value) > length:
                return (
                    f"Column '{column_name}' exceeds maximum "
                    f"length {length}."
                )

        elif data_type == "date":
            from datetime import date

            date.fromisoformat(value)

        else:
            return f"Unsupported data type '{data_type}'."

    except (ValueError, InvalidOperation):
        return (
            f"Column '{column_name}' has invalid value '{value}' "
            f"for data type '{data_type}'."
        )

    return None


def validate_record(
    record: dict[str, str | None],
    columns: list[dict[str, Any]],
) -> list[str]:
    """Validate one staged record against its column contract."""

    errors = []

    for column in columns:
        column_name = column["name"]

        # Check whether the expected column exists.
        if column_name not in record:
            errors.append(
                f"Column '{column_name}' is missing from the record."
            )
            continue

        value = record[column_name]

        # Validate NULL values.
        if not column["nullable"]:
            error = validate_not_null(value, column_name)

            if error:
                errors.append(error)

        # Validate empty strings.
        error = validate_empty(value, column)

        if error:
            errors.append(error)

        # Validate data type.
        error = validate_data_type(value, column)

        if error:
            errors.append(error)

    return errors