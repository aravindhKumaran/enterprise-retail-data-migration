
from unittest.mock import MagicMock
from uuid import UUID

from retail_migration.loading.rejection_writer import (
    get_rejected_raw_records,
)

from retail_migration.loading import rejection_writer
from retail_migration.loading.rejection_writer import (
    get_rejected_raw_records,
    write_rejected_records,
)

MIGRATION_RUN_ID = UUID(
    "5623d390-029c-42f6-a3b1-8f86b61f2963"
)

REGION_CONTRACT = {
    "table": {
        "target": {
            "table": "region",
        },
    }
}


def test_get_rejected_raw_records_returns_original_records():
    connection = MagicMock()
    cursor = MagicMock()

    cursor.fetchall.return_value = [
        (3, "ABC|ASIA|Sample comment|"),
        (7, "XYZ|EUROPE|Another comment|"),
    ]

    connection.cursor.return_value.__enter__.return_value = cursor

    result = get_rejected_raw_records(
        connection=connection,
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
        source_row_numbers=[3, 7],
    )

    assert result == {
        3: "ABC|ASIA|Sample comment|",
        7: "XYZ|EUROPE|Another comment|",
    }

    cursor.execute.assert_called_once()

    query_parameters = cursor.execute.call_args.args[1]

    assert query_parameters == (
        MIGRATION_RUN_ID,
        [3, 7],
    )


def test_get_rejected_raw_records_returns_empty_dict_when_no_rows():
    connection = MagicMock()

    result = get_rejected_raw_records(
        connection=connection,
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
        source_row_numbers=[],
    )

    assert result == {}
    connection.cursor.assert_not_called()


def test_get_rejected_raw_records_returns_empty_dict_when_no_records_found():
    connection = MagicMock()
    cursor = MagicMock()

    cursor.fetchall.return_value = []

    connection.cursor.return_value.__enter__.return_value = cursor

    result = get_rejected_raw_records(
        connection=connection,
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
        source_row_numbers=[99],
    )

    assert result == {}
    
    

def test_write_rejected_records_inserts_validation_failures(monkeypatch):
    connection = MagicMock()
    cursor = MagicMock()
    cursor.rowcount = 2

    connection.cursor.return_value.__enter__.return_value = cursor

    raw_records = {
        3: "ABC|ASIA|Sample comment|",
        7: "XYZ|EUROPE|Another comment|",
    }

    monkeypatch.setattr(
        rejection_writer,
        "get_rejected_raw_records",
        lambda **kwargs: raw_records,
    )

    validation_failures = [
        {
            "source_row_number": 3,
            "errors": [
                "Column 'r_regionkey' must contain a valid integer.",
                "Column 'r_name' cannot be empty.",
            ],
        },
        {
            "source_row_number": 7,
            "errors": [
                "Column 'r_regionkey' must contain a valid integer."
            ],
        },
    ]

    result = write_rejected_records(
        connection=connection,
        contract={
            "table": {
                "name": "region",
                "source": {"file_name": "region.tbl"},
                "target": {"table": "region"},
            }
        },
        migration_run_id=MIGRATION_RUN_ID,
        validation_failures=validation_failures,
    )

    assert result == 2
    cursor.executemany.assert_called_once()

    insert_values = cursor.executemany.call_args.args[1]

    assert insert_values == [
        (
            MIGRATION_RUN_ID,
            "region",
            "region.tbl",
            3,
            "ABC|ASIA|Sample comment|",
            "Column 'r_regionkey' must contain a valid integer.; "
            "Column 'r_name' cannot be empty.",
        ),
        (
            MIGRATION_RUN_ID,
            "region",
            "region.tbl",
            7,
            "XYZ|EUROPE|Another comment|",
            "Column 'r_regionkey' must contain a valid integer.",
        ),
    ]


def test_write_rejected_records_returns_zero_when_no_failures():
    connection = MagicMock()

    result = write_rejected_records(
        connection=connection,
        contract={
            "table": {
                "name": "region",
                "source": {"file_name": "region.tbl"},
            }
        },
        migration_run_id=MIGRATION_RUN_ID,
        validation_failures=[],
    )

    assert result == 0
    connection.cursor.assert_not_called()


def test_write_rejected_records_raises_when_staged_record_is_missing(
    monkeypatch,
):
    connection = MagicMock()

    monkeypatch.setattr(
        rejection_writer,
        "get_rejected_raw_records",
        lambda **kwargs: {},
    )

    validation_failures = [
        {
            "source_row_number": 3,
            "errors": [
                "Column 'r_regionkey' must contain a valid integer."
            ],
        }
    ]

    import pytest

    with pytest.raises(
        ValueError,
        match="Original staged records not found",
    ):
        write_rejected_records(
            connection=connection,
            contract={
                "table": {
                    "name": "region",
                    "source": {"file_name": "region.tbl"},
                }
            },
            migration_run_id=MIGRATION_RUN_ID,
            validation_failures=validation_failures,
        )

    connection.cursor.assert_not_called()

