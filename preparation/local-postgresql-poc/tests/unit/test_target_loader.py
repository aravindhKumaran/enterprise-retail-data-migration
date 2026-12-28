
"""Unit tests for the PostgreSQL target loader."""

from typing import Any
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from retail_migration.loading.target_loader import (
    build_target_load_statement,
    load_staged_records,
)


MIGRATION_RUN_ID = UUID("11111111-1111-4111-8111-111111111111")


def create_contract(
    table_name: str,
    columns: list[dict[str, Any]],
) -> dict[str, Any]:
    """Create a minimal table contract for testing."""

    return {
        "table": {
            "name": table_name,
            "source": {
                "type": "file",
                "file_name": f"{table_name}.tbl",
                "format": "pipe_delimited",
                "has_header": False,
                "trailing_delimiter": True,
            },
            "target": {
                "type": "postgresql",
                "database": "retail_legacy",
                "schema": "tpch",
                "table": table_name,
            },
            "load": {"strategy": "full"},
            "columns": columns,
        }
    }


def test_build_target_load_statement_for_region() -> None:
    """Build the INSERT ... SELECT statement for region."""

    contract = create_contract(
        "region",
        [
            {"name": "r_regionkey", "data_type": "integer"},
            {
                "name": "r_name",
                "data_type": "char",
                "length": 25,
            },
            {
                "name": "r_comment",
                "data_type": "varchar",
                "length": 152,
            },
        ],
    )

    statement = build_target_load_statement(contract)
    query = statement.as_string()

    assert "INSERT INTO" in query
    assert "tpch" in query
    assert "region" in query
    assert "r_regionkey" in query
    assert "r_name" in query
    assert "r_comment" in query

    assert 'stage."r_regionkey"::INTEGER' in query
    assert 'stage."r_name"::CHAR(25)' in query
    assert 'stage."r_comment"::VARCHAR(152)' in query

    assert "retail_ops" in query
    assert "region_stage" in query
    assert "migration_run_id = %s" in query
    assert "NOT EXISTS" in query
    assert "rejected_records" in query
    assert "source_row_number" in query


def test_build_target_load_statement_for_orders() -> None:
    """Build the statement with numeric and date casts."""

    contract = create_contract(
        "orders",
        [
            {"name": "o_orderkey", "data_type": "integer"},
            {
                "name": "o_totalprice",
                "data_type": "numeric",
                "precision": 15,
                "scale": 2,
            },
            {"name": "o_orderdate", "data_type": "date"},
        ],
    )

    statement = build_target_load_statement(contract)
    query = statement.as_string()

    assert "orders_stage" in query
    assert 'stage."o_orderkey"::INTEGER' in query
    assert 'stage."o_totalprice"::NUMERIC(15, 2)' in query
    assert 'stage."o_orderdate"::DATE' in query


def test_build_target_load_statement_rejects_unsupported_type() -> None:
    """Reject a column data type the loader does not support."""

    contract = create_contract(
        "region",
        [
            {
                "name": "r_regionkey",
                "data_type": "unsupported_type",
            },
        ],
    )

    with pytest.raises(
        ValueError,
        match="Unsupported target data type",
    ):
        build_target_load_statement(contract)


def test_load_staged_records_returns_inserted_count() -> None:
    """Return the number of rows inserted into the target table."""

    contract = create_contract(
        "region",
        [
            {"name": "r_regionkey", "data_type": "integer"},
            {
                "name": "r_name",
                "data_type": "char",
                "length": 25,
            },
            {
                "name": "r_comment",
                "data_type": "varchar",
                "length": 152,
            },
        ],
    )

    connection = MagicMock()
    connection.execute.return_value.rowcount = 5

    result = load_staged_records(
        connection,
        contract,
        MIGRATION_RUN_ID,
    )

    assert result == 5
    connection.transaction.assert_called_once()
    connection.execute.assert_called_once()

    execute_call = connection.execute.call_args

    assert execute_call.args[1] == (
        MIGRATION_RUN_ID,
        "region",
    )

    query = execute_call.args[0].as_string()
    assert "INSERT INTO" in query
    assert "region_stage" in query


def test_load_staged_records_propagates_database_errors() -> None:
    """Propagate database errors and roll back the transaction."""

    contract = create_contract(
        "region",
        [
            {"name": "r_regionkey", "data_type": "integer"},
        ],
    )

    connection = MagicMock()
    connection.execute.side_effect = RuntimeError(
        "Target table insert failed"
    )

    with pytest.raises(
        RuntimeError,
        match="Target table insert failed",
    ):
        load_staged_records(
            connection,
            contract,
            MIGRATION_RUN_ID,
        )

    connection.transaction.return_value.__exit__.assert_called_once()

    assert (
        connection.transaction.return_value.__exit__.call_args.args[0]
        is RuntimeError
    )
