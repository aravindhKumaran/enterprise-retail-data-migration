
"""Unit tests for the contract-driven source file reader."""

from pathlib import Path

import pytest

from retail_migration.loading.file_reader import (
    SourceRecord,
    read_records,
)


REGION_CONTRACT = {
    "table": {
        "name": "region",
        "source": {
            "type": "file",
            "file_name": "region.tbl",
            "format": "pipe_delimited",
            "has_header": False,
            "trailing_delimiter": True,
        },
        "columns": [
            {"name": "r_regionkey", "data_type": "integer"},
            {"name": "r_name", "data_type": "char"},
            {"name": "r_comment", "data_type": "varchar"},
        ],
    }
}


def test_read_valid_record(tmp_path: Path) -> None:
    """Read a valid record and preserve its original content."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|Sample comment|\n",
        encoding="utf-8",
    )

    records = list(read_records(source_file, REGION_CONTRACT))

    assert len(records) == 1
    assert isinstance(records[0], SourceRecord)

    assert records[0].source_row_number == 1
    assert records[0].fields == [
        "0",
        "AFRICA",
        "Sample comment",
    ]
    assert records[0].raw_record == "0|AFRICA|Sample comment|"


def test_remove_trailing_delimiter(tmp_path: Path) -> None:
    """Remove the final empty field while preserving the raw record."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "1|AMERICA|Another comment|\n",
        encoding="utf-8",
    )

    records = list(read_records(source_file, REGION_CONTRACT))

    assert len(records[0].fields) == 3
    assert records[0].fields[-1] == "Another comment"
    assert records[0].raw_record == "1|AMERICA|Another comment|"


def test_reject_incorrect_field_count(tmp_path: Path) -> None:
    """Reject records containing an unexpected number of fields."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid field count"):
        list(read_records(source_file, REGION_CONTRACT))


def test_reject_missing_trailing_delimiter(tmp_path: Path) -> None:
    """Reject records without the configured trailing delimiter."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|Sample comment\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Expected trailing delimiter"):
        list(read_records(source_file, REGION_CONTRACT))


def test_reject_missing_source_file(tmp_path: Path) -> None:
    """Raise an error when the source file does not exist."""

    source_file = tmp_path / "missing.tbl"

    with pytest.raises(FileNotFoundError, match="Source file not found"):
        list(read_records(source_file, REGION_CONTRACT))


def test_skip_header_when_configured(tmp_path: Path) -> None:
    """Skip the header while preserving the physical source row number."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "r_regionkey|r_name|r_comment\n"
        "0|AFRICA|Sample comment|\n",
        encoding="utf-8",
    )

    contract = {
        **REGION_CONTRACT,
        "table": {
            **REGION_CONTRACT["table"],
            "source": {
                **REGION_CONTRACT["table"]["source"],
                "has_header": True,
                "trailing_delimiter": True,
            },
        },
    }

    records = list(read_records(source_file, contract))

    assert len(records) == 1
    assert records[0].source_row_number == 2
    assert records[0].fields == [
        "0",
        "AFRICA",
        "Sample comment",
    ]
    assert records[0].raw_record == "0|AFRICA|Sample comment|"


def test_read_records_incrementally(tmp_path: Path) -> None:
    """Yield structured records one at a time."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|Comment one|\n"
        "1|AMERICA|Comment two|\n"
        "2|ASIA|Comment three|\n",
        encoding="utf-8",
    )

    records = read_records(source_file, REGION_CONTRACT)

    # Confirm that read_records returns a generator.
    assert iter(records) is records

    # Read the first record.
    first_record = next(records)

    assert first_record.source_row_number == 1
    assert first_record.fields == ["0", "AFRICA", "Comment one"]
    assert first_record.raw_record == "0|AFRICA|Comment one|"

    # Read the second record only when requested.
    second_record = next(records)

    assert second_record.source_row_number == 2
    assert second_record.fields == ["1", "AMERICA", "Comment two"]
    assert second_record.raw_record == "1|AMERICA|Comment two|"

    # Read the third record.
    third_record = next(records)

    assert third_record.source_row_number == 3
    assert third_record.fields == ["2", "ASIA", "Comment three"]
    assert third_record.raw_record == "2|ASIA|Comment three|"

    # No more records should remain.
    with pytest.raises(StopIteration):
        next(records)
