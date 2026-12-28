
"""Persist validation failures into the rejected records table."""

from typing import Any
from uuid import UUID

import psycopg
from psycopg import sql

from retail_migration.loading.stage_loader import get_staging_table_name

STAGING_SCHEMA = "retail_ops"
REJECTED_RECORDS_TABLE = "rejected_records"


def get_rejected_raw_records(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    source_row_numbers: list[int],
) -> dict[int, str]:
    """Retrieve original raw records for the specified rejected rows."""

    if not source_row_numbers:
        return {}

    staging_table = get_staging_table_name(contract)

    query = sql.SQL(
        """
        SELECT source_row_number, raw_record
        FROM {}.{}
        WHERE migration_run_id = %s
          AND source_row_number = ANY(%s)
        """
    ).format(
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(staging_table),
    )

    with connection.cursor() as cursor:
        cursor.execute(
            query,
            (migration_run_id, source_row_numbers),
        )

        return {
            source_row_number: raw_record
            for source_row_number, raw_record in cursor.fetchall()
        }


def write_rejected_records(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    validation_failures: list[dict[str, Any]],
) -> int:
    """Persist validation failures into the rejected records table."""

    if not validation_failures:
        return 0

    table_definition = contract["table"]
    source_table = table_definition["name"]
    source_file_name = table_definition["source"]["file_name"]

    source_row_numbers = [
        failure["source_row_number"]
        for failure in validation_failures
    ]

    raw_records = get_rejected_raw_records(
        connection=connection,
        contract=contract,
        migration_run_id=migration_run_id,
        source_row_numbers=source_row_numbers,
    )

    missing_rows = set(source_row_numbers) - set(raw_records)

    if missing_rows:
        raise ValueError(
            "Original staged records not found for rejected source rows: "
            f"{sorted(missing_rows)}"
        )

    insert_statement = sql.SQL(
        """
        INSERT INTO {}.{} (
            migration_run_id,
            source_table,
            source_file_name,
            source_row_number,
            raw_record,
            rejection_reason
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (
            migration_run_id,
            source_table,
            source_row_number
        )
        DO UPDATE SET
            source_file_name = EXCLUDED.source_file_name,
            raw_record = EXCLUDED.raw_record,
            rejection_reason = EXCLUDED.rejection_reason,
            rejected_at = CURRENT_TIMESTAMP
        """
    ).format(
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(REJECTED_RECORDS_TABLE),
    )

    insert_values = []

    for failure in validation_failures:
        source_row_number = failure["source_row_number"]
        errors = failure["errors"]

        rejection_reason = "; ".join(errors)

        insert_values.append(
            (
                migration_run_id,
                source_table,
                source_file_name,
                source_row_number,
                raw_records[source_row_number],
                rejection_reason,
            )
        )

    with connection.cursor() as cursor:
        cursor.executemany(insert_statement, insert_values)
        return cursor.rowcount
