
"""Unit tests for migration runner dependency ordering."""

import pytest
from uuid import uuid4
from unittest.mock import Mock
from psycopg import sql

from contextlib import nullcontext
from unittest.mock import patch

import retail_migration.loading.migration_runner as migration_runner

from retail_migration.loading.migration_runner import validate_migration_run

from retail_migration.loading.migration_runner import get_table_load_order


def make_contract(
    table_name: str,
    foreign_key_tables: list[str] | None = None,
) -> dict:
    """Build a minimal table contract for dependency-order tests."""

    foreign_keys = [
        {
            "columns": ["source_id"],
            "references": {
                "table": referenced_table,
                "columns": ["id"],
            },
        }
        for referenced_table in (foreign_key_tables or [])
    ]

    return {
        "table": {
            "name": table_name,
            "foreign_keys": foreign_keys,
        }
    }


def assert_precedes(
    load_order: list[str],
    prerequisite: str,
    dependent: str,
) -> None:
    """Assert that a prerequisite appears before its dependent."""

    assert load_order.index(prerequisite) < load_order.index(dependent)


def test_tables_are_ordered_after_their_dependencies():
    """A referenced table must load before the table that references it."""

    contracts = {
        "region": make_contract("region"),
        "nation": make_contract("nation", ["region"]),
        "supplier": make_contract("supplier", ["nation"]),
        "customer": make_contract("customer", ["nation"]),
        "orders": make_contract("orders", ["customer"]),
        "part": make_contract("part"),
        "partsupp": make_contract("partsupp", ["part", "supplier"]),
        "lineitem": make_contract(
            "lineitem",
            ["orders", "part", "partsupp"],
        ),
    }

    load_order = get_table_load_order(contracts)

    assert len(load_order) == len(contracts)
    assert set(load_order) == set(contracts)

    assert_precedes(load_order, "region", "nation")
    assert_precedes(load_order, "nation", "supplier")
    assert_precedes(load_order, "nation", "customer")
    assert_precedes(load_order, "customer", "orders")
    assert_precedes(load_order, "part", "partsupp")
    assert_precedes(load_order, "supplier", "partsupp")
    assert_precedes(load_order, "orders", "lineitem")
    assert_precedes(load_order, "partsupp", "lineitem")
    assert_precedes(load_order, "part", "lineitem")


def test_independent_tables_can_be_ordered_deterministically():
    """Repeated calls should produce the same order for the same contracts."""

    contracts = {
        "supplier": make_contract("supplier"),
        "region": make_contract("region"),
        "part": make_contract("part"),
    }

    first_order = get_table_load_order(contracts)
    second_order = get_table_load_order(contracts)

    assert first_order == second_order


def test_missing_referenced_table_contract_raises_error():
    """A contract cannot reference a table absent from the contract set."""

    contracts = {
        "nation": make_contract("nation", ["region"]),
    }

    with pytest.raises(ValueError):
        get_table_load_order(contracts)


def test_circular_dependencies_raise_error():
    """Circular foreign-key dependencies cannot be topologically ordered."""

    contracts = {
        "table_a": make_contract("table_a", ["table_b"]),
        "table_b": make_contract("table_b", ["table_a"]),
    }

    with pytest.raises(ValueError):
        get_table_load_order(contracts)



def make_mock_connection(
    parent_status: str | None = "RUNNING",
    table_statuses: list[tuple[str, str]] | None = None,
) -> Mock:
    """Create a mock connection for migration metadata validation."""

    connection = Mock()

    def execute_side_effect(query, params=None):
        cursor = Mock()

        if "migration_runs" in query:
            cursor.fetchone.return_value = (
                (parent_status,) if parent_status is not None else None
            )
        elif "migration_run_tables" in query:
            cursor.fetchall.return_value = table_statuses or []
        else:
            raise AssertionError(f"Unexpected SQL query: {query}")

        return cursor

    connection.execute.side_effect = execute_side_effect
    return connection


def test_valid_migration_run_accepts_pending_and_completed_tables():
    """A RUNNING parent with PENDING and COMPLETED tables is valid."""

    connection = make_mock_connection(
        parent_status="RUNNING",
        table_statuses=[
            ("region", "COMPLETED"),
            ("nation", "COMPLETED"),
            ("supplier", "PENDING"),
        ],
    )

    validate_migration_run(
        connection,
        uuid4(),
        {"region", "nation", "supplier"},
    )


def test_migration_run_rejects_parent_not_running():
    """A migration run must be RUNNING before processing begins."""

    connection = make_mock_connection(
        parent_status="COMPLETED",
        table_statuses=[],
    )

    with pytest.raises(ValueError):
        validate_migration_run(
            connection,
            uuid4(),
            {"region"},
        )


def test_migration_run_rejects_missing_table_metadata():
    """Every contract table must have a migration metadata record."""

    connection = make_mock_connection(
        parent_status="RUNNING",
        table_statuses=[
            ("region", "PENDING"),
        ],
    )

    with pytest.raises(ValueError):
        validate_migration_run(
            connection,
            uuid4(),
            {"region", "nation"},
        )


def test_migration_run_rejects_unexpected_table_status():
    """The current runner must reject unsupported table states."""

    connection = make_mock_connection(
        parent_status="RUNNING",
        table_statuses=[
            ("region", "FAILED"),
        ],
    )

    with pytest.raises(ValueError):
        validate_migration_run(
            connection,
            uuid4(),
            {"region"},
        )



def make_preparation_contract() -> dict:
    """Build a minimal contract for table preparation tests."""

    return {
        "table": {
            "name": "region",
            "source": {
                "file_name": "region.tbl",
            },
        }
    }


def test_prepare_table_preserves_rejection_count(tmp_path):
    """Preparation must return rejected records without loading the target."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text("sample data\n", encoding="utf-8")

    connection = Mock()
    connection.transaction.return_value = nullcontext()

    contract = make_preparation_contract()
    migration_run_id = uuid4()

    with (
        patch.object(
            migration_runner,
            "stage_table",
            return_value=5,
        ) as mock_stage,
        patch.object(
            migration_runner,
            "run_staged_data_validation",
            return_value={
                "total_records_checked": 5,
                "total_rejected": 2,
                "validation_failures": [],
            },
        ) as mock_validate,
    ):
        result = migration_runner.prepare_table(
            connection,
            contract,
            migration_run_id,
            tmp_path,
        )

    assert result == {
        "staged_count": 5,
        "valid_count": 3,
        "rejected_count": 2,
    }

    mock_stage.assert_called_once()
    mock_validate.assert_called_once()

    # Preparation must not mark a table VALIDATED when records were rejected.
    executed_statuses = [
        call.args[1][0]
        for call in connection.execute.call_args_list
        if (
            "UPDATE retail_ops.migration_run_tables" in call.args[0]
            and "status = %s" in call.args[0]
        )
    ]

    assert "VALIDATING" in executed_statuses
    assert "VALIDATED" not in executed_statuses


def test_prepare_table_rejects_validation_count_mismatch(tmp_path):
    """Preparation must fail if validation does not check every staged row."""

    source_file = tmp_path / "region.tbl"
    source_file.write_text("sample data\n", encoding="utf-8")

    connection = Mock()
    connection.transaction.return_value = nullcontext()

    with (
        patch.object(
            migration_runner,
            "stage_table",
            return_value=5,
        ),
        patch.object(
            migration_runner,
            "run_staged_data_validation",
            return_value={
                "total_records_checked": 4,
                "total_rejected": 0,
                "validation_failures": [],
            },
        ),
    ):
        with pytest.raises(ValueError, match="Validation count mismatch"):
            migration_runner.prepare_table(
                connection,
                make_preparation_contract(),
                uuid4(),
                tmp_path,
            )

    # The preparation transaction must have been entered.
    connection.transaction.assert_called_once()



def make_target_contract() -> dict:
    """Build a minimal target contract for loading tests."""

    return {
        "table": {
            "name": "region",
            "target": {
                "schema": "tpch",
                "table": "region",
            },
        }
    }


def test_load_and_verify_table_succeeds():
    """Successful loading must mark the table COMPLETED."""

    connection = Mock()
    connection.transaction.return_value = nullcontext()

    migration_run_id = uuid4()

    with (
        patch.object(
            migration_runner,
            "get_target_record_count",
            side_effect=[0, 5],
        ),
        patch.object(
            migration_runner,
            "load_staged_records",
            return_value=5,
        ) as mock_load,
    ):
        loaded_count = migration_runner.load_and_verify_table(
            connection,
            make_target_contract(),
            migration_run_id,
            expected_count=5,
        )

    assert loaded_count == 5
    mock_load.assert_called_once()

    update_call = next(
        call
        for call in connection.execute.call_args_list
        if "status = 'COMPLETED'" in call.args[0]
    )

    assert update_call.args[1] == (
        migration_run_id,
        "region",
    )


def test_load_and_verify_table_rejects_load_count_mismatch():
    """A load count mismatch must prevent completion."""

    connection = Mock()
    connection.transaction.return_value = nullcontext()

    with (
        patch.object(
            migration_runner,
            "get_target_record_count",
            return_value=0,
        ),
        patch.object(
            migration_runner,
            "load_staged_records",
            return_value=4,
        ),
    ):
        with pytest.raises(ValueError, match="Load count mismatch"):
            migration_runner.load_and_verify_table(
                connection,
                make_target_contract(),
                uuid4(),
                expected_count=5,
            )

    assert not any(
        "status = 'COMPLETED'" in call.args[0]
        for call in connection.execute.call_args_list
    )


def test_load_and_verify_table_rejects_target_verification_failure():
    """A target count mismatch must prevent completion."""

    connection = Mock()
    connection.transaction.return_value = nullcontext()

    with (
        patch.object(
            migration_runner,
            "get_target_record_count",
            side_effect=[0, 4],
        ),
        patch.object(
            migration_runner,
            "load_staged_records",
            return_value=5,
        ),
    ):
        with pytest.raises(ValueError, match="Target verification failed"):
            migration_runner.load_and_verify_table(
                connection,
                make_target_contract(),
                uuid4(),
                expected_count=5,
            )

    assert not any(
        "status = 'COMPLETED'" in call.args[0]
        for call in connection.execute.call_args_list
    )



def test_run_migration_blocks_table_when_dependency_failed(tmp_path):
    """A dependent table must be BLOCKED when its prerequisite failed."""

    migration_run_id = uuid4()
    connection = Mock()
    connection.transaction.return_value = nullcontext()

    contracts = {
        "region": make_contract("region"),
        "nation": make_contract("nation", ["region"]),
    }

    connection.execute.return_value.fetchall.side_effect = [
        [
            ("region", "PENDING"),
            ("nation", "PENDING"),
        ],
        [
            ("region", "FAILED"),
            ("nation", "BLOCKED"),
        ],
    ]

    with (
        patch.object(
            migration_runner,
            "load_and_validate_contracts",
            return_value=contracts,
        ),
        patch.object(
            migration_runner,
            "validate_migration_run",
        ),
        patch.object(
            migration_runner,
            "process_table",
            side_effect=[
                RuntimeError("Simulated region failure"),
            ],
        ) as mock_process,
        patch.object(
            migration_runner,
            "update_parent_run_status",
            return_value="FAILED",
        ),
    ):
        result = migration_runner.run_migration(
            connection,
            migration_run_id,
            tmp_path,
        )

    assert result == "FAILED"

    # Only region should be processed.
    mock_process.assert_called_once()

    # The nation table must be marked BLOCKED.
    blocked_update = [
        call
        for call in connection.execute.call_args_list
        if "UPDATE retail_ops.migration_run_tables" in call.args[0]
        and "status = %s" in call.args[0]
        and call.args[1][0] == "BLOCKED"
    ]

    assert len(blocked_update) == 1
    assert blocked_update[0].args[1][4] == "nation"



def test_run_migration_continues_independent_tables_after_failure(tmp_path):
    """A failure must not prevent independent tables from migrating."""

    migration_run_id = uuid4()
    connection = Mock()
    connection.transaction.return_value = nullcontext()

    contracts = {
        "region": make_contract("region"),
        "nation": make_contract("nation", ["region"]),
        "part": make_contract("part"),
    }

    connection.execute.return_value.fetchall.side_effect = [
        [
            ("region", "PENDING"),
            ("nation", "PENDING"),
            ("part", "PENDING"),
        ],
        [
            ("region", "FAILED"),
            ("nation", "BLOCKED"),
            ("part", "COMPLETED"),
        ],
    ]

    def process_table_side_effect(
        connection,
        contract,
        migration_run_id,
        source_directory,
    ):
        table_name = contract["table"]["name"]

        if table_name == "region":
            raise RuntimeError("Simulated region failure")

        return 100

    with (
        patch.object(
            migration_runner,
            "load_and_validate_contracts",
            return_value=contracts,
        ),
        patch.object(
            migration_runner,
            "validate_migration_run",
        ),
        patch.object(
            migration_runner,
            "process_table",
            side_effect=process_table_side_effect,
        ) as mock_process,
        patch.object(
            migration_runner,
            "update_parent_run_status",
            return_value="FAILED",
        ),
    ):
        result = migration_runner.run_migration(
            connection,
            migration_run_id,
            tmp_path,
        )

    assert result == "FAILED"

    processed_tables = [
        call.args[1]["table"]["name"]
        for call in mock_process.call_args_list
    ]

    assert processed_tables == ["part", "region"]



def test_process_table_prevents_loading_when_records_are_rejected(
    tmp_path,
):
    """Rejected records must prevent target loading."""

    connection = Mock()
    migration_run_id = uuid4()
    contract = make_target_contract()

    with (
        patch.object(
            migration_runner,
            "prepare_table",
            return_value={
                "staged_count": 5,
                "valid_count": 3,
                "rejected_count": 2,
            },
        ) as mock_prepare,
        patch.object(
            migration_runner,
            "load_and_verify_table",
        ) as mock_load,
    ):
        with pytest.raises(
            ValueError,
            match="Validation rejected 2 records",
        ):
            migration_runner.process_table(
                connection,
                contract,
                migration_run_id,
                tmp_path,
            )

    mock_prepare.assert_called_once()
    mock_load.assert_not_called()
