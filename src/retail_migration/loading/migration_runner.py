
"""Orchestrate a full table migration run."""

from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
from psycopg import sql

from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.contract_runner import (
    CONTRACTS_DIRECTORY,
    validate_cross_table_references,
)
from retail_migration.loading.contract_validator import validate_contract
from retail_migration.loading.schema_validator import validate_database_schema
from retail_migration.loading.stage_loader import stage_table
from retail_migration.loading.staging_validation_runner import (
    run_staged_data_validation,
)
from retail_migration.loading.target_loader import load_staged_records


def load_and_validate_contracts(
    connection: psycopg.Connection,
) -> dict[str, dict[str, Any]]:
    """Load contracts and validate their definitions and relationships."""

    contract_files = sorted(CONTRACTS_DIRECTORY.glob("*.yaml"))

    if not contract_files:
        raise FileNotFoundError(
            f"No YAML contracts found in {CONTRACTS_DIRECTORY}"
        )

    contracts: dict[str, dict[str, Any]] = {}

    for contract_file in contract_files:
        contract = load_contract(contract_file)
        validate_contract(contract)

        table_name = contract["table"]["name"]

        if table_name in contracts:
            raise ValueError(
                f"Duplicate contract found for table '{table_name}'."
            )

        contracts[table_name] = contract

    relationship_errors = validate_cross_table_references(contracts)

    if relationship_errors:
        raise ValueError(
            "Cross-table contract validation failed:\n"
            + "\n".join(relationship_errors)
        )

    target_databases = {
        contract["table"]["target"]["database"]
        for contract in contracts.values()
    }

    if len(target_databases) != 1:
        raise ValueError(
            "All contracts must currently target the same database."
        )

    expected_database = next(iter(target_databases))
    actual_database = connection.execute(
        "SELECT current_database();"
    ).fetchone()[0]

    if actual_database != expected_database:
        raise ValueError(
            f"Connected to '{actual_database}', but contracts "
            f"specify '{expected_database}'."
        )

    if not validate_database_schema(contracts, connection):
        raise ValueError("PostgreSQL schema validation failed.")

    print(f"\nValidated {len(contracts)} table contracts.")

    return contracts


def get_table_load_order(
    contracts: dict[str, dict[str, Any]],
) -> list[str]:
    """Derive a dependency-safe table loading order."""

    dependencies: dict[str, set[str]] = {}
    dependents: dict[str, set[str]] = {
        table_name: set() for table_name in contracts
    }

    for table_name, contract in contracts.items():
        table_dependencies = {
            foreign_key["references"]["table"]
            for foreign_key in contract["table"]["foreign_keys"]
        }

        missing_dependencies = table_dependencies - contracts.keys()

        if missing_dependencies:
            raise ValueError(
                f"Table '{table_name}' references tables without "
                f"contracts: {sorted(missing_dependencies)}"
            )

        dependencies[table_name] = table_dependencies

        for dependency in table_dependencies:
            dependents[dependency].add(table_name)

    ready = sorted(
        table_name
        for table_name, table_dependencies in dependencies.items()
        if not table_dependencies
    )

    load_order: list[str] = []

    while ready:
        table_name = ready.pop(0)
        load_order.append(table_name)

        for dependent in sorted(dependents[table_name]):
            dependencies[dependent].remove(table_name)

            if not dependencies[dependent] and dependent not in load_order:
                ready.append(dependent)

        ready.sort()

    if len(load_order) != len(contracts):
        remaining = sorted(set(contracts) - set(load_order))

        raise ValueError(
            f"Circular table dependencies detected: {remaining}"
        )

    return load_order


def validate_migration_run(
    connection: psycopg.Connection,
    migration_run_id: UUID,
    table_names: set[str],
) -> None:
    """Confirm that the migration run exists and has valid table metadata."""

    run = connection.execute(
        """
        SELECT status
        FROM retail_ops.migration_runs
        WHERE migration_run_id = %s;
        """,
        (migration_run_id,),
    ).fetchone()

    if run is None:
        raise ValueError(
            f"Migration run '{migration_run_id}' does not exist."
        )

    if run[0] != "RUNNING":
        raise ValueError(
            f"Migration run must be RUNNING, but its status is '{run[0]}'."
        )

    rows = connection.execute(
        """
        SELECT table_name, status
        FROM retail_ops.migration_run_tables
        WHERE migration_run_id = %s;
        """,
        (migration_run_id,),
    ).fetchall()

    metadata_tables = {
        table_name: status for table_name, status in rows
    }

    if set(metadata_tables) != table_names:
        missing = table_names - metadata_tables.keys()
        unexpected = metadata_tables.keys() - table_names

        raise ValueError(
            "Migration table metadata does not match contracts. "
            f"Missing: {sorted(missing)}. "
            f"Unexpected: {sorted(unexpected)}."
        )

    unsupported_statuses = {
        table_name: status
        for table_name, status in metadata_tables.items()
        if status not in {"PENDING", "COMPLETED"}
    }

    if unsupported_statuses:
        raise ValueError(
            "This runner only supports PENDING and COMPLETED table "
            f"statuses. Found: {unsupported_statuses}"
        )


def update_table_status(
    connection: psycopg.Connection,
    migration_run_id: UUID,
    table_name: str,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update table status within the caller's transaction."""

    connection.execute(
        """
        UPDATE retail_ops.migration_run_tables
        SET
            status = %s,
            error_message = %s,
            completed_at = CASE
                WHEN %s IN ('COMPLETED', 'FAILED', 'BLOCKED')
                THEN CURRENT_TIMESTAMP
                ELSE NULL
            END
        WHERE migration_run_id = %s
          AND table_name = %s;
        """,
        (
            status,
            error_message,
            status,
            migration_run_id,
            table_name,
        ),
    )


def update_table_counts(
    connection: psycopg.Connection,
    migration_run_id: UUID,
    table_name: str,
    source_count: int,
    staged_count: int,
    valid_count: int = 0,
    rejected_count: int = 0,
) -> None:
    """Persist record counts for a migration table."""

    connection.execute(
        """
        UPDATE retail_ops.migration_run_tables
        SET
            source_record_count = %s,
            staged_record_count = %s,
            valid_record_count = %s,
            rejected_record_count = %s
        WHERE migration_run_id = %s
          AND table_name = %s;
        """,
        (
            source_count,
            staged_count,
            valid_count,
            rejected_count,
            migration_run_id,
            table_name,
        ),
    )


def get_target_record_count(
    connection: psycopg.Connection,
    contract: dict[str, Any],
) -> int:
    """Return the current number of records in a target table."""

    target = contract["table"]["target"]

    statement = sql.SQL(
        "SELECT COUNT(*) FROM {}.{};"
    ).format(
        sql.Identifier(target["schema"]),
        sql.Identifier(target["table"]),
    )

    return connection.execute(statement).fetchone()[0]


def prepare_table(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    source_directory: Path,
) -> dict[str, int]:
    """Stage and validate a table, preserving rejection evidence."""

    table_definition = contract["table"]
    table_name = table_definition["name"]

    source_file = (
        source_directory / table_definition["source"]["file_name"]
    )

    if not source_file.is_file():
        raise FileNotFoundError(
            f"Source file not found: {source_file}"
        )

    print(f"\nPreparing table: {table_name}")

    # Commit any earlier read transaction before starting preparation.
    connection.commit()

    with connection.transaction():
        connection.execute(
            """
            UPDATE retail_ops.migration_run_tables
            SET started_at = CURRENT_TIMESTAMP
            WHERE migration_run_id = %s
              AND table_name = %s;
            """,
            (migration_run_id, table_name),
        )

        print("  Staging source records...")

        staged_count = stage_table(
            connection,
            contract,
            source_file,
            migration_run_id,
        )

        if staged_count == 0:
            raise ValueError(
                f"No records were staged for table '{table_name}'."
            )

        update_table_counts(
            connection,
            migration_run_id,
            table_name,
            source_count=staged_count,
            staged_count=staged_count,
        )

        update_table_status(
            connection,
            migration_run_id,
            table_name,
            "STAGED",
        )

        print(f"  Staged records: {staged_count}")
        print("  Validating staged records...")

        update_table_status(
            connection,
            migration_run_id,
            table_name,
            "VALIDATING",
        )

        validation_result = run_staged_data_validation(
            connection,
            contract,
            migration_run_id,
        )

        total_checked = validation_result["total_records_checked"]
        rejected_count = validation_result["total_rejected"]
        valid_count = total_checked - rejected_count

        if total_checked != staged_count:
            raise ValueError(
                f"Validation count mismatch for '{table_name}': "
                f"{total_checked} checked, {staged_count} staged."
            )

        update_table_counts(
            connection,
            migration_run_id,
            table_name,
            source_count=staged_count,
            staged_count=staged_count,
            valid_count=valid_count,
            rejected_count=rejected_count,
        )

        if rejected_count == 0:
            update_table_status(
                connection,
                migration_run_id,
                table_name,
                "VALIDATED",
            )

    # The preparation transaction has committed here.
    # Staged data and rejection evidence are now durable.

    print(f"  Valid records: {valid_count}")
    print(f"  Rejected records: {rejected_count}")

    return {
        "staged_count": staged_count,
        "valid_count": valid_count,
        "rejected_count": rejected_count,
    }


def load_and_verify_table(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    expected_count: int,
) -> int:
    """Load and verify target records in one atomic transaction."""

    table_name = contract["table"]["name"]

    # Ensure the target preflight query runs outside the load transaction.
    connection.commit()

    target_count_before = get_target_record_count(
        connection,
        contract,
    )

    connection.commit()

    if target_count_before != 0:
        raise ValueError(
            f"Target table '{table_name}' contains "
            f"{target_count_before} records. "
            "Refusing to perform a full load."
        )

    print("  Loading target records...")

    with connection.transaction():
        loaded_count = load_staged_records(
            connection,
            contract,
            migration_run_id,
        )

        if loaded_count != expected_count:
            raise ValueError(
                f"Load count mismatch for '{table_name}': "
                f"expected {expected_count}, loaded {loaded_count}."
            )

        target_count_after = get_target_record_count(
            connection,
            contract,
        )

        if target_count_after != loaded_count:
            raise ValueError(
                f"Target verification failed for '{table_name}': "
                f"expected {loaded_count}, found {target_count_after}."
            )

        connection.execute(
            """
            UPDATE retail_ops.migration_run_tables
            SET
                status = 'COMPLETED',
                error_message = NULL,
                completed_at = CURRENT_TIMESTAMP
            WHERE migration_run_id = %s
              AND table_name = %s;
            """,
            (migration_run_id, table_name),
        )

    print(f"  Loaded records: {loaded_count}")
    print("  Target verification: PASSED")
    print(f"  Result: {table_name} COMPLETED")

    return loaded_count


def process_table(
    connection: psycopg.Connection,
    contract: dict[str, Any],
    migration_run_id: UUID,
    source_directory: Path,
) -> int:
    """Prepare, validate, load, and verify one table."""

    table_name = contract["table"]["name"]

    preparation_result = prepare_table(
        connection,
        contract,
        migration_run_id,
        source_directory,
    )

    rejected_count = preparation_result["rejected_count"]

    if rejected_count > 0:
        raise ValueError(
            f"Validation rejected {rejected_count} records "
            f"for '{table_name}'. Target loading was prevented."
        )

    return load_and_verify_table(
        connection,
        contract,
        migration_run_id,
        expected_count=preparation_result["valid_count"],
    )


def update_parent_run_status(
    connection: psycopg.Connection,
    migration_run_id: UUID,
) -> str:
    """Determine and persist the final migration run status."""

    connection.commit()

    rows = connection.execute(
        """
        SELECT status
        FROM retail_ops.migration_run_tables
        WHERE migration_run_id = %s;
        """,
        (migration_run_id,),
    ).fetchall()

    connection.commit()

    statuses = [row[0] for row in rows]

    if "FAILED" in statuses:
        final_status = "FAILED"
        error_message = "One or more tables failed migration."
    elif any(
        status in {"BLOCKED", "PENDING"}
        for status in statuses
    ):
        final_status = "BLOCKED"
        error_message = "One or more tables could not be completed."
    elif statuses and all(status == "COMPLETED" for status in statuses):
        final_status = "COMPLETED"
        error_message = None
    else:
        final_status = "BLOCKED"
        error_message = "Migration did not reach a terminal state."

    with connection.transaction():
        connection.execute(
            """
            UPDATE retail_ops.migration_runs
            SET
                status = %s,
                completed_at = CURRENT_TIMESTAMP,
                error_message = %s
            WHERE migration_run_id = %s;
            """,
            (
                final_status,
                error_message,
                migration_run_id,
            ),
        )

    return final_status



def run_migration(
    connection: psycopg.Connection,
    migration_run_id: UUID,
    source_directory: Path,
) -> str:
    """Execute a complete contract-driven table migration run."""

    source_directory = Path(source_directory)

    print("\nStarting retail data migration...")
    print(f"Migration run ID: {migration_run_id}")
    print(f"Source directory: {source_directory}")

    contracts = load_and_validate_contracts(connection)

    load_order = get_table_load_order(contracts)

    print("\nDependency-based table load order:")

    for position, table_name in enumerate(load_order, start=1):
        print(f"  {position}. {table_name}")

    validate_migration_run(
        connection,
        migration_run_id,
        set(contracts),
    )

    connection.commit()

    table_statuses = {
        row[0]: row[1]
        for row in connection.execute(
            """
            SELECT table_name, status
            FROM retail_ops.migration_run_tables
            WHERE migration_run_id = %s;
            """,
            (migration_run_id,),
        ).fetchall()
    }

    connection.commit()

    dependencies = {
        table_name: {
            foreign_key["references"]["table"]
            for foreign_key in contract["table"]["foreign_keys"]
        }
        for table_name, contract in contracts.items()
    }

    for table_name in load_order:
        if table_statuses[table_name] == "COMPLETED":
            print(f"\nSkipping {table_name}: already COMPLETED.")
            continue

        failed_dependencies = sorted(
            dependency
            for dependency in dependencies[table_name]
            if table_statuses[dependency] != "COMPLETED"
        )

        if failed_dependencies:
            reason = (
                "Blocked because prerequisite tables are not completed: "
                f"{', '.join(failed_dependencies)}."
            )

            with connection.transaction():
                update_table_status(
                    connection,
                    migration_run_id,
                    table_name,
                    "BLOCKED",
                    reason,
                )

            table_statuses[table_name] = "BLOCKED"

            print(f"\nBLOCKED: {table_name}")
            print(f"  {reason}")
            continue

        try:
            process_table(
                connection,
                contracts[table_name],
                migration_run_id,
                source_directory,
            )

            table_statuses[table_name] = "COMPLETED"

        except Exception as exc:
            error_message = str(exc)

            with connection.transaction():
                update_table_status(
                    connection,
                    migration_run_id,
                    table_name,
                    "FAILED",
                    error_message,
                )

            table_statuses[table_name] = "FAILED"

            print(f"\nFAILED: {table_name}")
            print(f"  Reason: {error_message}")

    final_status = update_parent_run_status(
        connection,
        migration_run_id,
    )

    print("\nMIGRATION SUMMARY")
    print("-----------------")

    for table_name in load_order:
        print(f"{table_name:<15} {table_statuses[table_name]}")

    print(f"\nOverall migration status: {final_status}")

    return final_status
