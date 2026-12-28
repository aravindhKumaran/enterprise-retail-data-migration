
"""Orchestrate staged-data validation and rejection persistence."""

from typing import Any
from uuid import UUID

import psycopg

from retail_migration.loading.rejection_writer import (
    write_rejected_records,
)
from retail_migration.loading.staged_data_validator import (
    DEFAULT_BATCH_SIZE,
    validate_staged_records_with_summary,
)


def run_staged_data_validation(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict[str, Any]:
    """Validate staged records and persist invalid records."""

    table_name = contract["table"]["name"]

    validation_result = validate_staged_records_with_summary(
        connection=connection,
        contract=contract,
        migration_run_id=migration_run_id,
        batch_size=batch_size,
    )

    validation_failures = validation_result["validation_failures"]

    rejected_count = write_rejected_records(
        connection=connection,
        contract=contract,
        migration_run_id=migration_run_id,
        validation_failures=validation_failures,
    )

    return {
        "table_name": table_name,
        "total_records_checked": validation_result["total_records_checked"],
        "total_rejected": rejected_count,
        "validation_failures": validation_failures,
    }
