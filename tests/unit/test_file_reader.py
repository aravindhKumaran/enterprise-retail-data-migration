
"""Unit tests for the contract-driven source file reader."""

from pathlib import Path

import pytest

from retail_migration.loading.file_reader import read_records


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
    """Read a valid pipe-delimited record."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|Sample comment|\n",
        encoding="utf-8",
    )

    records = list(read_records(source_file, REGION_CONTRACT))

    assert records == [
        ["0", "AFRICA", "Sample comment"]
    ]


def test_remove_trailing_delimiter(tmp_path: Path) -> None:
    """Remove the final empty field caused by a trailing delimiter."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "1|AMERICA|Another comment|\n",
        encoding="utf-8",
    )

    records = list(read_records(source_file, REGION_CONTRACT))

    assert len(records[0]) == 3
    assert records[0][-1] == "Another comment"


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
    """Skip the first record when the source file has a header."""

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

    assert records == [["0", "AFRICA", "Sample comment"]]
    
    
def test_read_records_incrementally(tmp_path: Path) -> None:
    """Yield records one at a time without materializing the entire file."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text(
        "0|AFRICA|Comment one|\n"
        "1|AMERICA|Comment two|\n"
        "2|ASIA|Comment three|\n",
        encoding="utf-8",
    )

    records = read_records(source_file, REGION_CONTRACT)

    # Confirm that read_records returns an iterator (generator).
    assert iter(records) is records

    # Read the first record.
    first_record = next(records)

    assert first_record == ["0", "AFRICA", "Comment one"]

    # Read the second record only when requested.
    second_record = next(records)

    assert second_record == ["1", "AMERICA", "Comment two"]

    # Read the third record.
    third_record = next(records)

    assert third_record == ["2", "ASIA", "Comment three"]

    # No more records should remain.
    with pytest.raises(StopIteration):
        next(records)