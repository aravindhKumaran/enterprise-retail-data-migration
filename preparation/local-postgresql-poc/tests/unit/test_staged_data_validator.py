
"""Unit tests for staged record batch retrieval."""

from unittest.mock import MagicMock, call
from uuid import UUID

import pytest

from retail_migration.loading.staged_data_validator import (
    iter_staged_record_batches,
    validate_staged_records
)
from retail_migration.loading.data_validator import validate_record

from retail_migration.loading.staged_data_validator import (
    validate_staged_records_with_summary,
)


MIGRATION_RUN_ID = UUID("5623d390-029c-42f6-a3b1-8f86b61f2963")

REGION_CONTRACT = {
    "table": {
        "target": {
            "table": "region",
        },
        "columns": [
            {
                "name": "r_regionkey",
                "nullable": False,
                "data_type": "INTEGER",
            },
            {
                "name": "r_name",
                "nullable": False,
                "data_type": "CHAR",
                "length": 25,
            },
            {
                "name": "r_comment",
                "nullable": True,
                "data_type": "VARCHAR",
                "length": 152,
            },
        ],
    }
}


def create_connection_mock(batches):
    connection = MagicMock()
    cursor = MagicMock()

    cursor.description = [
        MagicMock(name="source_row_number"),
        MagicMock(name="r_regionkey"),
        MagicMock(name="r_name"),
        MagicMock(name="r_comment"),
    ]

    cursor.description = [
        MagicMock() for _ in range(4)
    ]

    for description, name in zip(
        cursor.description,
        ["source_row_number", "r_regionkey", "r_name", "r_comment"],
    ):
        description.name = name

    cursor.fetchmany.side_effect = [*batches, []]
    connection.cursor.return_value.__enter__.return_value = cursor

    return connection, cursor


def test_iter_staged_record_batches_returns_batches():
    rows = [
        (1, "0", "AFRICA", "Comment 1"),
        (2, "1", "AMERICA", "Comment 2"),
        (3, "2", "ASIA", "Comment 3"),
    ]

    connection, cursor = create_connection_mock(
        [
            rows[:2],
            rows[2:],
        ]
    )

    batches = list(
        iter_staged_record_batches(
            connection,
            REGION_CONTRACT,
            MIGRATION_RUN_ID,
            batch_size=2,
        )
    )

    assert len(batches) == 2
    assert len(batches[0]) == 2
    assert len(batches[1]) == 1

    assert batches[0][0] == {
        "source_row_number": 1,
        "r_regionkey": "0",
        "r_name": "AFRICA",
        "r_comment": "Comment 1",
    }

    cursor.execute.assert_called_once()
    cursor.fetchmany.assert_has_calls([call(2), call(2), call(2)])


def test_iter_staged_record_batches_handles_empty_table():
    connection, _ = create_connection_mock([])

    batches = list(
        iter_staged_record_batches(
            connection,
            REGION_CONTRACT,
            MIGRATION_RUN_ID,
        )
    )

    assert batches == []


@pytest.mark.parametrize("batch_size", [0, -1])
def test_iter_staged_record_batches_rejects_invalid_batch_size(
    batch_size,
):
    connection = MagicMock()

    with pytest.raises(ValueError, match="Batch size must be greater than zero"):
        list(
            iter_staged_record_batches(
                connection,
                REGION_CONTRACT,
                MIGRATION_RUN_ID,
                batch_size=batch_size,
            )
        )

    connection.cursor.assert_not_called()


def test_validate_staged_records_returns_validation_failures(monkeypatch):
    from retail_migration.loading import staged_data_validator

    batches = [
        [
            {
                "source_row_number": 1,
                "r_regionkey": "0",
                "r_name": "AFRICA",
                "r_comment": "Valid comment",
            },
            {
                "source_row_number": 2,
                "r_regionkey": "ABC",
                "r_name": "AMERICA",
                "r_comment": "Valid comment",
            },
        ]
    ]

    monkeypatch.setattr(
        staged_data_validator,
        "iter_staged_record_batches",
        lambda **kwargs: iter(batches),
    )

    failures = validate_staged_records(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
    )

    assert len(failures) == 1
    assert failures[0]["source_row_number"] == 2
    assert len(failures[0]["errors"]) == 1


def test_validate_staged_records_returns_empty_list_when_all_valid(
    monkeypatch,
):
    from retail_migration.loading import staged_data_validator

    batches = [
        [
            {
                "source_row_number": 1,
                "r_regionkey": "0",
                "r_name": "AFRICA",
                "r_comment": "Valid comment",
            },
        ]
    ]

    monkeypatch.setattr(
        staged_data_validator,
        "iter_staged_record_batches",
        lambda **kwargs: iter(batches),
    )

    failures = validate_staged_records(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
    )

    assert failures == []
    


def test_validate_staged_records_with_summary_counts_all_records(
    monkeypatch,
):
    batches = [
        [
            {
                "source_row_number": 1,
                "r_regionkey": 0,
                "r_name": "AFRICA",
                "r_comment": "Comment",
            },
            {
                "source_row_number": 2,
                "r_regionkey": "ABC",
                "r_name": "AMERICA",
                "r_comment": "Comment",
            },
        ],
        [
            {
                "source_row_number": 3,
                "r_regionkey": 2,
                "r_name": "ASIA",
                "r_comment": "Comment",
            },
        ],
    ]

    monkeypatch.setattr(
        "retail_migration.loading.staged_data_validator.iter_staged_record_batches",
        lambda **kwargs: iter(batches),
    )

    result = validate_staged_records_with_summary(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
        batch_size=2,
    )

    assert result["total_records_checked"] == 3
    assert len(result["validation_failures"]) == 1
    assert result["validation_failures"][0]["source_row_number"] == 2


def test_validate_staged_records_with_summary_handles_empty_staging(
    monkeypatch,
):
    monkeypatch.setattr(
        "retail_migration.loading.staged_data_validator.iter_staged_record_batches",
        lambda **kwargs: iter([]),
    )

    result = validate_staged_records_with_summary(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
    )

    assert result == {
        "total_records_checked": 0,
        "validation_failures": [],
    }
