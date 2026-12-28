
"""Integration tests for the migration runner."""

from copy import deepcopy
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg import sql

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.migration_runner import load_and_verify_table


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REGION_CONTRACT_PATH = PROJECT_ROOT / "contracts" / "tables" / "region.yaml"


def create_test_tables(connection, table_name: str, stage_table_name: str):
    """Create isolated target and staging tables for an integration test."""

    connection.execute(
        sql.SQL(
            """
            CREATE TABLE tpch.{} (
                LIKE tpch.region INCLUDING ALL
            );
            """
        ).format(sql.Identifier(table_name))
    )

    connection.execute(
        sql.SQL(
            """
            CREATE TABLE retail_ops.{} (
                LIKE retail_ops.region_stage INCLUDING ALL
            );
            """
        ).format(sql.Identifier(stage_table_name))
    )


def create_migration_metadata(connection, migration_run_id, table_name):
    """Create real migration metadata records."""

    connection.execute(
        """
        INSERT INTO retail_ops.migration_runs (
            migration_run_id,
            status,
            started_at
        )
        VALUES (%s, 'RUNNING', CURRENT_TIMESTAMP);
        """,
        (migration_run_id,),
    )

    connection.execute(
        """
        INSERT INTO retail_ops.migration_run_tables (
            migration_run_id,
            table_name,
            status,
            started_at
        )
        VALUES (%s, %s, 'PENDING', CURRENT_TIMESTAMP);
        """,
        (migration_run_id, table_name),
    )


def insert_staged_records(connection, stage_table_name, migration_run_id):
    """Insert two staged records for the migration."""

    connection.execute(
        sql.SQL(
            """
            INSERT INTO retail_ops.{} (
                migration_run_id,
                source_row_number,
                r_regionkey,
                r_name,
                r_comment,
                raw_record
            )
            VALUES
                (%s, 1, 90001, 'TEST REGION 1',
                 'First test record',
                 '90001|TEST REGION 1|First test record|'),
                (%s, 2, 90002, 'TEST REGION 2',
                 'Second test record',
                 '90002|TEST REGION 2|Second test record|');
            """
        ).format(sql.Identifier(stage_table_name)),
        (migration_run_id, migration_run_id),
    )


def cleanup_test_data(
    connection,
    migration_run_id,
    table_name,
    stage_table_name,
):
    """Remove only objects and metadata created by this test."""

    connection.execute(
        """
        DELETE FROM retail_ops.migration_run_tables
        WHERE migration_run_id = %s;
        """,
        (migration_run_id,),
    )

    connection.execute(
        """
        DELETE FROM retail_ops.migration_runs
        WHERE migration_run_id = %s;
        """,
        (migration_run_id,),
    )

    connection.execute(
        sql.SQL("DROP TABLE IF EXISTS retail_ops.{};").format(
            sql.Identifier(stage_table_name)
        )
    )

    connection.execute(
        sql.SQL("DROP TABLE IF EXISTS tpch.{};").format(
            sql.Identifier(table_name)
        )
    )


def make_test_contract(table_name: str):
    """Create an isolated contract based on the region contract."""

    contract = deepcopy(load_contract(REGION_CONTRACT_PATH))
    contract["table"]["name"] = table_name
    contract["table"]["target"]["table"] = table_name

    return contract


def test_load_and_verify_table_successfully_loads_records():
    """Successful loading persists target records and COMPLETED status."""

    migration_run_id = uuid4()
    unique_suffix = uuid4().hex

    table_name = f"migration_runner_test_{unique_suffix}"
    stage_table_name = f"{table_name}_stage"

    contract = make_test_contract(table_name)

    with get_connection() as connection:
        try:
            create_test_tables(connection, table_name, stage_table_name)

            create_migration_metadata(
                connection,
                migration_run_id,
                table_name,
            )

            insert_staged_records(
                connection,
                stage_table_name,
                migration_run_id,
            )

            connection.commit()

            loaded_count = load_and_verify_table(
                connection,
                contract,
                migration_run_id,
                expected_count=2,
            )

            assert loaded_count == 2

            target_count = connection.execute(
                sql.SQL("SELECT COUNT(*) FROM tpch.{};").format(
                    sql.Identifier(table_name)
                )
            ).fetchone()[0]

            assert target_count == 2

            table_status = connection.execute(
                """
                SELECT status
                FROM retail_ops.migration_run_tables
                WHERE migration_run_id = %s
                  AND table_name = %s;
                """,
                (migration_run_id, table_name),
            ).fetchone()[0]

            assert table_status == "COMPLETED"

        finally:
            connection.rollback()
            cleanup_test_data(
                connection,
                migration_run_id,
                table_name,
                stage_table_name,
            )
            connection.commit()


def test_load_and_verify_table_rolls_back_on_verification_failure():
    """Target records and completion status roll back on verification failure."""

    migration_run_id = uuid4()
    unique_suffix = uuid4().hex

    table_name = f"migration_runner_rollback_test_{unique_suffix}"
    stage_table_name = f"{table_name}_stage"

    contract = make_test_contract(table_name)

    with get_connection() as connection:
        try:
            create_test_tables(connection, table_name, stage_table_name)

            create_migration_metadata(
                connection,
                migration_run_id,
                table_name,
            )

            insert_staged_records(
                connection,
                stage_table_name,
                migration_run_id,
            )

            connection.commit()

            # There are only two staged records, but we deliberately
            # tell the loader to expect three.
            with pytest.raises(ValueError):
                load_and_verify_table(
                    connection,
                    contract,
                    migration_run_id,
                    expected_count=3,
                )

            # The target INSERT must have been rolled back.
            target_count = connection.execute(
                sql.SQL("SELECT COUNT(*) FROM tpch.{};").format(
                    sql.Identifier(table_name)
                )
            ).fetchone()[0]

            assert target_count == 0

            # The COMPLETED metadata update must also have been rolled back.
            table_status = connection.execute(
                """
                SELECT status
                FROM retail_ops.migration_run_tables
                WHERE migration_run_id = %s
                  AND table_name = %s;
                """,
                (migration_run_id, table_name),
            ).fetchone()[0]

            assert table_status == "PENDING"

        finally:
            connection.rollback()
            cleanup_test_data(
                connection,
                migration_run_id,
                table_name,
                stage_table_name,
            )
            connection.commit()
