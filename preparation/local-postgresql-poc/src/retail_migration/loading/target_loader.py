
"""Load validated staged records into PostgreSQL target tables."""

from typing import Any
from uuid import UUID

import psycopg
from psycopg import sql

from retail_migration.loading.stage_loader import (
    STAGING_SCHEMA,
    get_staging_table_name,
)


def build_target_load_statement(
    contract: dict[str, Any],
) -> sql.Composed:
    """Build an INSERT ... SELECT statement from a table contract."""

    table_definition = contract["table"]
    target_definition = table_definition["target"]

    target_schema = target_definition["schema"]
    target_table = target_definition["table"]
    table_name = table_definition["name"]
    columns = table_definition["columns"]

    staging_table = get_staging_table_name(contract)

    target_columns = []
    source_expressions = []

    for column in columns:
        column_name = column["name"]
        data_type = column["data_type"]

        if data_type in {"char", "varchar"}:
            postgres_type = (
                "CHAR" if data_type == "char" else "VARCHAR"
            )
            type_expression = sql.SQL("{}({})").format(
                sql.SQL(postgres_type),
                sql.Literal(column["length"]),
            )

        elif data_type == "numeric":
            type_expression = sql.SQL("NUMERIC({}, {})").format(
                sql.Literal(column["precision"]),
                sql.Literal(column["scale"]),
            )

        elif data_type == "integer":
            type_expression = sql.SQL("INTEGER")

        elif data_type == "date":
            type_expression = sql.SQL("DATE")

        else:
            raise ValueError(
                f"Unsupported target data type '{data_type}' "
                f"for column '{column_name}'."
            )

        target_columns.append(sql.Identifier(column_name))

        source_expressions.append(
            sql.SQL("stage.{}::{}").format(
                sql.Identifier(column_name),
                type_expression,
            )
        )

    statement = sql.SQL(
        """
        INSERT INTO {}.{} ({})
        SELECT {}
        FROM {}.{} AS stage
        WHERE stage.migration_run_id = %s
          AND NOT EXISTS (
              SELECT 1
              FROM {}.{} AS rejected
              WHERE rejected.migration_run_id =
                    stage.migration_run_id
                AND rejected.source_table = %s
                AND rejected.source_row_number =
                    stage.source_row_number
          )
        """
    ).format(
        sql.Identifier(target_schema),
        sql.Identifier(target_table),
        sql.SQL(", ").join(target_columns),
        sql.SQL(", ").join(source_expressions),
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier(staging_table),
        sql.Identifier(STAGING_SCHEMA),
        sql.Identifier("rejected_records"),
    )

    return statement


def load_staged_records(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
) -> int:
    """Load validated staged records into the target table."""

    table_name = contract["table"]["name"]

    statement = build_target_load_statement(contract)

    with connection.transaction():
        cursor = connection.execute(
            statement,
            (migration_run_id, table_name),
        )

        loaded_count = cursor.rowcount

    return loaded_count
