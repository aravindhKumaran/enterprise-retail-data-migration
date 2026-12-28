
from unittest.mock import MagicMock

from uuid import UUID

import pytest

from retail_migration.loading import staging_validation_runner


MIGRATION_RUN_ID = UUID(
    "5623d390-029c-42f6-a3b1-8f86b61f2963"
)

REGION_CONTRACT = {
    "table": {
        "name": "region",
    }
}


def test_run_staged_data_validation_returns_summary(monkeypatch):
    validation_failures = [
        {
            "source_row_number": 3,
            "errors": [
                "Column 'r_regionkey' has invalid value 'ABC'."
            ],
        }
    ]

    monkeypatch.setattr(
        staging_validation_runner,
        "validate_staged_records_with_summary",
        lambda **kwargs: {
            "total_records_checked": 5,
            "validation_failures": validation_failures,
        },
    )

    monkeypatch.setattr(
        staging_validation_runner,
        "write_rejected_records",
        lambda **kwargs: 1,
    )

    result = staging_validation_runner.run_staged_data_validation(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
        batch_size=2,
    )

    assert result == {
        "table_name": "region",
        "total_records_checked": 5,
        "total_rejected": 1,
        "validation_failures": validation_failures,
    }


def test_run_staged_data_validation_with_no_failures(monkeypatch):
    monkeypatch.setattr(
        staging_validation_runner,
        "validate_staged_records_with_summary",
        lambda **kwargs: {
            "total_records_checked": 5,
            "validation_failures": [],
        },
    )

    writer = MagicMock(return_value=0)

    monkeypatch.setattr(
        staging_validation_runner,
        "write_rejected_records",
        writer,
    )

    result = staging_validation_runner.run_staged_data_validation(
        connection=MagicMock(),
        contract=REGION_CONTRACT,
        migration_run_id=MIGRATION_RUN_ID,
    )

    assert result["total_records_checked"] == 5
    assert result["total_rejected"] == 0
    assert result["validation_failures"] == []

    writer.assert_called_once()



import pytest


def test_run_staged_data_validation_propagates_validation_errors(
    monkeypatch,
):
    def raise_validation_error(**kwargs):
        raise RuntimeError("Staging validation failed")

    monkeypatch.setattr(
        staging_validation_runner,
        "validate_staged_records_with_summary",
        raise_validation_error,
    )

    writer = MagicMock()

    monkeypatch.setattr(
        staging_validation_runner,
        "write_rejected_records",
        writer,
    )

    with pytest.raises(
        RuntimeError,
        match="Staging validation failed",
    ):
        staging_validation_runner.run_staged_data_validation(
            connection=MagicMock(),
            contract=REGION_CONTRACT,
            migration_run_id=MIGRATION_RUN_ID,
        )

    writer.assert_not_called()


def test_run_staged_data_validation_propagates_rejection_write_errors(
    monkeypatch,
):
    monkeypatch.setattr(
        staging_validation_runner,
        "validate_staged_records_with_summary",
        lambda **kwargs: {
            "total_records_checked": 5,
            "validation_failures": [
                {
                    "source_row_number": 3,
                    "errors": ["Invalid region key"],
                }
            ],
        },
    )

    def raise_writer_error(**kwargs):
        raise RuntimeError("Rejection persistence failed")

    monkeypatch.setattr(
        staging_validation_runner,
        "write_rejected_records",
        raise_writer_error,
    )

    with pytest.raises(
        RuntimeError,
        match="Rejection persistence failed",
    ):
        staging_validation_runner.run_staged_data_validation(
            connection=MagicMock(),
            contract=REGION_CONTRACT,
            migration_run_id=MIGRATION_RUN_ID,
        )
