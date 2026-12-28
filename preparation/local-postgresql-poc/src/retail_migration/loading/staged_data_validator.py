
"""Retrieve and validate staged records from PostgreSQL in batches."""

from collections.abc import Iterator
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg import sql

from retail_migration.loading.data_validator import validate_record
from retail_migration.loading.stage_loader import get_staging_table_name


STAGING_SCHEMA = "retail_ops"
DEFAULT_BATCH_SIZE = 10_000


def iter_staged_record_batches(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> Iterator[list[dict[str, Any]]]:
    """Yield staged records for a migration run in batches."""

    if batch_size <= 0:
        raise ValueError("Batch size must be greater than zero.")

    table_definition = contract["table"]
    staging_table = get_staging_table_name(contract)

    source_columns = [
        column["name"]
        for column in table_definition["columns"]
    ]

    selected_columns = [
        "source_row_number",
        *source_columns,
    ]

    select_statement = sql.SQL(
        """
        SELECT {}
        FROM {}.{}
        WHERE migration_run_id = %s
        ORDER BY source_row_number
        """
    ).format(
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in selected_columns
        ),
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(staging_table),
    )

    cursor_name = f"staged_records_{uuid4().hex}"

    with connection.cursor(name=cursor_name) as cursor:
        cursor.execute(select_statement, (migration_run_id,))

        column_names = [
            description.name
            for description in cursor.description
        ]

        while True:
            rows = cursor.fetchmany(batch_size)

            if not rows:
                break

            batch = [
                dict(zip(column_names, row))
                for row in rows
            ]

            yield batch


def validate_staged_records_with_summary(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict[str, Any]:
    """Validate staged records and return the count and failures."""

    columns = contract["table"]["columns"]

    total_records_checked = 0
    validation_failures = []

    for batch in iter_staged_record_batches(
        connection=connection,
        contract=contract,
        migration_run_id=migration_run_id,
        batch_size=batch_size,
    ):
        for record in batch:
            total_records_checked += 1

            source_row_number = record["source_row_number"]

            errors = validate_record(
                record=record,
                columns=columns,
            )

            if errors:
                validation_failures.append(
                    {
                        "source_row_number": source_row_number,
                        "errors": errors,
                    }
                )

    return {
        "total_records_checked": total_records_checked,
        "validation_failures": validation_failures,
    }


def validate_staged_records(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> list[dict[str, Any]]:
    """Validate staged records and return validation failures."""

    result = validate_staged_records_with_summary(
        connection=connection,
        contract=contract,
        migration_run_id=migration_run_id,
        batch_size=batch_size,
    )

    return result["validation_failures"]
