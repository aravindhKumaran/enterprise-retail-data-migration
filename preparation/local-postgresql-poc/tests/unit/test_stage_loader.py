
"""Unit tests for the PostgreSQL staging loader."""

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest
from psycopg import sql

from retail_migration.loading.file_reader import SourceRecord
from retail_migration.loading.stage_loader import (
    get_staging_table_name,
    stage_table,
)


MIGRATION_RUN_ID = UUID("11111111-1111-4111-8111-111111111111")


def create_contract(table_name: str) -> dict[str, Any]:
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
            "columns": [
                {"name": "r_regionkey"},
                {"name": "r_name"},
                {"name": "r_comment"},
            ],
        }
    }


def test_get_staging_table_name_for_region() -> None:
    """Derive region_stage from the region target table."""

    contract = create_contract("region")

    result = get_staging_table_name(contract)

    assert result == "region_stage"


def test_get_staging_table_name_for_customer() -> None:
    """Derive customer_stage from the customer target table."""

    contract = create_contract("customer")

    result = get_staging_table_name(contract)

    assert result == "customer_stage"


def test_get_staging_table_name_uses_contract_metadata() -> None:
    """Use the target table name rather than the contract name."""

    contract = create_contract("region")
    contract["table"]["name"] = "different_name"

    result = get_staging_table_name(contract)

    assert result == "region_stage"


def test_reject_empty_target_table_name() -> None:
    """Reject an empty target table name."""

    contract = create_contract("region")
    contract["table"]["target"]["table"] = ""

    with pytest.raises(
        ValueError,
        match="Target table name cannot be empty",
    ):
        get_staging_table_name(contract)


def test_stage_table_loads_records() -> None:
    """Load parsed source records into the staging table."""

    contract = create_contract("region")

    records = [
        SourceRecord(
            source_row_number=1,
            fields=["0", "AFRICA", "First region"],
            raw_record="0|AFRICA|First region|",
        ),
        SourceRecord(
            source_row_number=2,
            fields=["1", "AMERICA", "Second region"],
            raw_record="1|AMERICA|Second region|",
        ),
    ]

    connection = MagicMock()
    connection.info.encoding = "utf-8"
    cursor = connection.cursor.return_value.__enter__.return_value
    copy = cursor.copy.return_value.__enter__.return_value

    with patch(
        "retail_migration.loading.stage_loader.read_records",
        return_value=records,
    ):
        result = stage_table(
            connection,
            contract,
            Path("region.tbl"),
            MIGRATION_RUN_ID,
        )

    assert result == 2
    assert copy.write_row.call_count == 2

    assert copy.write_row.call_args_list[0].args[0] == (
        MIGRATION_RUN_ID,
        1,
        "0",
        "AFRICA",
        "First region",
        "0|AFRICA|First region|",
    )

    assert copy.write_row.call_args_list[1].args[0] == (
        MIGRATION_RUN_ID,
        2,
        "1",
        "AMERICA",
        "Second region",
        "1|AMERICA|Second region|",
    )


def test_stage_table_deletes_only_current_run_records() -> None:
    """Delete staging records using the supplied migration run ID."""

    contract = create_contract("region")

    connection = MagicMock()
    connection.info.encoding = "utf-8"
    cursor = connection.cursor.return_value.__enter__.return_value

    with patch(
        "retail_migration.loading.stage_loader.read_records",
        return_value=[],
    ):
        result = stage_table(
            connection,
            contract,
            Path("region.tbl"),
            MIGRATION_RUN_ID,
        )

    assert result == 0

    delete_call = connection.execute.call_args

    assert delete_call.args[1] == (MIGRATION_RUN_ID,)

    delete_query = delete_call.args[0].as_string()

    assert "DELETE FROM" in delete_query
    assert "retail_ops" in delete_query
    assert "region_stage" in delete_query
    assert "migration_run_id = %s" in delete_query


def test_stage_table_excludes_loaded_at_from_copy_columns() -> None:
    """Allow PostgreSQL to populate loaded_at using its default."""

    contract = create_contract("region")

    connection = MagicMock()
    connection.info.encoding = "utf-8"
    cursor = connection.cursor.return_value.__enter__.return_value

    with patch(
        "retail_migration.loading.stage_loader.read_records",
        return_value=[],
    ):
        stage_table(
            connection,
            contract,
            Path("region.tbl"),
            MIGRATION_RUN_ID,
        )

    copy_query = cursor.copy.call_args.args[0].as_string()

    assert "migration_run_id" in copy_query
    assert "source_row_number" in copy_query
    assert "r_regionkey" in copy_query
    assert "r_name" in copy_query
    assert "r_comment" in copy_query
    assert "raw_record" in copy_query
    assert "loaded_at" not in copy_query


def test_stage_table_rolls_back_when_file_reading_fails() -> None:
    """Propagate file-reading errors and roll back the transaction."""

    contract = create_contract("region")

    connection = MagicMock()
    connection.info.encoding = "utf-8"

    with patch(
        "retail_migration.loading.stage_loader.read_records",
        side_effect=FileNotFoundError("Source file not found"),
    ):
        with pytest.raises(
            FileNotFoundError,
            match="Source file not found",
        ):
            stage_table(
                connection,
                contract,
                Path("missing.tbl"),
                MIGRATION_RUN_ID,
            )

    connection.transaction.return_value.__exit__.assert_called_once()
    assert (
        connection.transaction.return_value.__exit__.call_args.args[0]
        is FileNotFoundError
    )
