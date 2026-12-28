
"""
Contract-driven source file reader.

Purpose:
    Read delimited source files using metadata defined in YAML contracts.

Responsibilities:
    1. Validate the source file configuration.
    2. Read records incrementally, one line at a time.
    3. Split records using the configured delimiter.
    4. Handle optional trailing delimiters.
    5. Validate record field counts against contract columns.
    6. Preserve original source row numbers and raw records.

Design:
    This module only reads and interprets source files.
    It does not connect to databases or perform data loading.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DELIMITER_MAPPING = {
    "pipe_delimited": "|",
}


@dataclass(frozen=True, slots=True)
class SourceRecord:
    """Represent one parsed source record with its original content."""

    source_row_number: int
    fields: list[str]
    raw_record: str


def read_records(
    file_path: Path,
    contract: dict[str, Any],
) -> Iterator[SourceRecord]:
    """Read source file records according to a table contract."""

    table_definition = contract["table"]
    source_definition = table_definition["source"]

    if source_definition["type"] != "file":
        raise ValueError("Only file-based sources are supported.")

    source_format = source_definition["format"]

    if source_format not in DELIMITER_MAPPING:
        raise ValueError(
            f"Unsupported source format: {source_format}"
        )

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    delimiter = DELIMITER_MAPPING[source_format]
    has_header = source_definition["has_header"]
    trailing_delimiter = source_definition["trailing_delimiter"]
    expected_column_count = len(table_definition["columns"])

    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            raw_record = line.rstrip("\r\n")

            if not raw_record:
                raise ValueError(
                    f"Empty record found at line {line_number}."
                )

            if has_header and line_number == 1:
                continue

            fields = raw_record.split(delimiter)

            if trailing_delimiter:
                if fields[-1] != "":
                    raise ValueError(
                        f"Expected trailing delimiter at "
                        f"line {line_number}."
                    )

                fields.pop()

            if len(fields) != expected_column_count:
                raise ValueError(
                    f"Invalid field count at line {line_number}. "
                    f"Expected {expected_column_count}, "
                    f"found {len(fields)}."
                )

            yield SourceRecord(
                source_row_number=line_number,
                fields=fields,
                raw_record=raw_record,
            )
