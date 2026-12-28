
"""Load source records into PostgreSQL raw staging tables."""

from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
from psycopg import sql

from retail_migration.loading.file_reader import read_records


STAGING_SCHEMA = "retail_ops"


def get_staging_table_name(contract: dict[str, Any]) -> str:
    """Derive the staging table name from a table contract."""

    table_definition = contract["table"]
    target_definition = table_definition["target"]

    target_table = target_definition["table"]

    if not target_table:
        raise ValueError("Target table name cannot be empty.")

    return f"{target_table}_stage"


def stage_table(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    source_file: Path,
    migration_run_id: UUID,
) -> int:
    """Load source file records into a persistent raw staging table."""

    table_definition = contract["table"]

    target_table = get_staging_table_name(contract)

    source_columns = [
        column["name"]
        for column in table_definition["columns"]
    ]

    copy_columns = [
        "migration_run_id",
        "source_row_number",
        *source_columns,
        "raw_record",
    ]

    copy_statement = sql.SQL(
        "COPY {}.{} ({}) FROM STDIN"
    ).format(
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(target_table),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in copy_columns
        ),
    )

    delete_statement = sql.SQL(
        "DELETE FROM {}.{} WHERE migration_run_id = %s"
    ).format(
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(target_table),
    )

    records_loaded = 0

    # Replace existing staging records atomically for this run and table.
    with connection.transaction():

        connection.execute(
            delete_statement,
            (migration_run_id,),
        )

        with connection.cursor() as cursor:

            with cursor.copy(copy_statement) as copy:

                for record in read_records(
                    source_file,
                    contract,
                ):
                    row = (
                        migration_run_id,
                        record.source_row_number,
                        *record.fields,
                        record.raw_record,
                    )

                    copy.write_row(row)
                    records_loaded += 1

    return records_loaded
