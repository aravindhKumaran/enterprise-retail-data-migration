from uuid import UUID

import pytest

from retail_migration.database import get_connection
from retail_migration.loading.contract_loader import load_contract
from retail_migration.loading.staged_data_validator import (
    iter_staged_record_batches,
    validate_staged_records,
)
from retail_migration.loading.rejection_writer import write_rejected_records
from retail_migration.loading.staging_validation_runner import (
    run_staged_data_validation,
)
from retail_migration.loading.target_loader import load_staged_records

PROJECT_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]

MIGRATION_RUN_ID = UUID(
    "5623d390-029c-42f6-a3b1-8f86b61f2963"
)


@pytest.fixture
def region_contract():
    return load_contract(
        PROJECT_ROOT / "contracts" / "tables" / "region.yaml"
    )


def test_iter_staged_record_batches_reads_postgresql_data(region_contract):
    with get_connection() as connection:
        batches = list(
            iter_staged_record_batches(
                connection=connection,
                contract=region_contract,
                migration_run_id=MIGRATION_RUN_ID,
                batch_size=2,
            )
        )

    assert len(batches) == 3
    assert [len(batch) for batch in batches] == [2, 2, 1]
    assert sum(len(batch) for batch in batches) == 5


def test_validate_staged_records_against_postgresql(region_contract):
    with get_connection() as connection:
        failures = validate_staged_records(
            connection=connection,
            contract=region_contract,
            migration_run_id=MIGRATION_RUN_ID,
            batch_size=2,
        )

    assert failures == []
    
    
def test_validate_staged_records_detects_invalid_record(region_contract):
    test_run_id = UUID(
        "99999999-9999-4999-8999-999999999999"
    )

    with get_connection() as connection:
        try:
            with connection.transaction():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.region_stage (
                            migration_run_id,
                            source_row_number,
                            r_regionkey,
                            r_name,
                            r_comment,
                            raw_record
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            test_run_id,
                            1,
                            "ABC",
                            "TEST REGION",
                            "Test comment",
                            "ABC|TEST REGION|Test comment|",
                        ),
                    )

                failures = validate_staged_records(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    batch_size=2,
                )

                assert len(failures) == 1
                assert failures[0]["source_row_number"] == 1
                assert failures[0]["errors"]

                raise RuntimeError("Rollback test data")

        except RuntimeError as exc:
            assert str(exc) == "Rollback test data"
            


def test_write_rejected_records_persists_and_updates_rejections(
    region_contract,
):
    test_run_id = UUID(
        "88888888-8888-4888-8888-888888888888"
    )

    raw_record = "ABC|TEST REGION|Test comment|"

    with get_connection() as connection:
        try:
            with connection.transaction():
            
                # 1. Create the migration run.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.migration_runs (
                            migration_run_id,
                            status
                        )
                        VALUES (%s, %s)
                        """,
                        (test_run_id, "RUNNING"),
                    )                
        
                # 1. Insert an invalid record into staging.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.region_stage (
                            migration_run_id,
                            source_row_number,
                            r_regionkey,
                            r_name,
                            r_comment,
                            raw_record
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            test_run_id,
                            1,
                            "ABC",
                            "TEST REGION",
                            "Test comment",
                            raw_record,
                        ),
                    )

                # 2. Validate the staged record.
                failures = validate_staged_records(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    batch_size=2,
                )

                assert len(failures) == 1
                assert failures[0]["source_row_number"] == 1

                # 3. Write the rejection to PostgreSQL.
                inserted_count = write_rejected_records(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    validation_failures=failures,
                )

                assert inserted_count == 1

                # 4. Verify the rejection was persisted.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            source_table,
                            source_file_name,
                            source_row_number,
                            raw_record,
                            rejection_reason
                        FROM retail_ops.rejected_records
                        WHERE migration_run_id = %s
                        """,
                        (test_run_id,),
                    )

                    rejected_record = cursor.fetchone()

                assert rejected_record is not None
                assert rejected_record[0] == "region"
                assert rejected_record[1] == "region.tbl"
                assert rejected_record[2] == 1
                assert rejected_record[3] == raw_record
                assert rejected_record[4]

                # 5. Retry with an updated validation reason.
                retry_failures = [
                    {
                        "source_row_number": 1,
                        "errors": [
                            "Updated validation error for retry test."
                        ],
                    }
                ]

                updated_count = write_rejected_records(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    validation_failures=retry_failures,
                )

                assert updated_count == 1

                # 6. Verify retry updated the existing row,
                # rather than creating a duplicate.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            COUNT(*),
                            MAX(rejection_reason)
                        FROM retail_ops.rejected_records
                        WHERE migration_run_id = %s
                          AND source_table = 'region'
                          AND source_row_number = 1
                        """,
                        (test_run_id,),
                    )

                    count, rejection_reason = cursor.fetchone()

                assert count == 1
                assert rejection_reason == (
                    "Updated validation error for retry test."
                )

                raise RuntimeError("Rollback integration test data")

        except RuntimeError as exc:
            assert str(exc) == "Rollback integration test data"


def test_run_staged_data_validation_end_to_end(region_contract):
    test_run_id = UUID(
        "77777777-7777-4777-8777-777777777777"
    )

    raw_record = "ABC|TEST REGION|Test comment|"

    with get_connection() as connection:
        try:
            with connection.transaction():

                # 1. Create the migration run.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.migration_runs (
                            migration_run_id,
                            status
                        )
                        VALUES (%s, %s)
                        """,
                        (test_run_id, "RUNNING"),
                    )

                # 2. Insert an invalid record into staging.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.region_stage (
                            migration_run_id,
                            source_row_number,
                            r_regionkey,
                            r_name,
                            r_comment,
                            raw_record
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            test_run_id,
                            1,
                            "ABC",
                            "TEST REGION",
                            "Test comment",
                            raw_record,
                        ),
                    )

                # 3. Execute the complete orchestration.
                result = run_staged_data_validation(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    batch_size=2,
                )

                # 4. Verify the returned summary.
                assert result["table_name"] == "region"
                assert result["total_records_checked"] == 1
                assert result["total_rejected"] == 1
                assert len(result["validation_failures"]) == 1
                assert (
                    result["validation_failures"][0]["source_row_number"]
                    == 1
                )

                # 5. Verify the rejection was persisted.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            source_table,
                            source_file_name,
                            source_row_number,
                            raw_record,
                            rejection_reason
                        FROM retail_ops.rejected_records
                        WHERE migration_run_id = %s
                        """,
                        (test_run_id,),
                    )

                    rejected_record = cursor.fetchone()

                assert rejected_record is not None
                assert rejected_record[0] == "region"
                assert rejected_record[1] == "region.tbl"
                assert rejected_record[2] == 1
                assert rejected_record[3] == raw_record
                assert rejected_record[4]

                # Roll back all test data.
                raise RuntimeError("Rollback integration test data")

        except RuntimeError as exc:
            assert str(exc) == "Rollback integration test data"



def test_load_staged_records_excludes_rejected_records(region_contract):
    """Load valid staged records and exclude rejected records."""

    test_run_id = UUID(
        "66666666-6666-4666-8666-666666666666"
    )

    valid_region_key = 999999

    with get_connection() as connection:
        try:
            with connection.transaction():

                # 1. Create the migration run.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO retail_ops.migration_runs (
                            migration_run_id,
                            status
                        )
                        VALUES (%s, %s)
                        """,
                        (test_run_id, "RUNNING"),
                    )

                # 2. Insert one valid and one invalid staged record.
                with connection.cursor() as cursor:
                    cursor.executemany(
                        """
                        INSERT INTO retail_ops.region_stage (
                            migration_run_id,
                            source_row_number,
                            r_regionkey,
                            r_name,
                            r_comment,
                            raw_record
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        [
                            (
                                test_run_id,
                                1,
                                str(valid_region_key),
                                "TEST REGION",
                                "Valid test record",
                                "999999|TEST REGION|Valid test record|",
                            ),
                            (
                                test_run_id,
                                2,
                                "ABC",
                                "INVALID REGION",
                                "Invalid test record",
                                "ABC|INVALID REGION|Invalid test record|",
                            ),
                        ],
                    )

                # 3. Validate staged records and persist rejections.
                validation_result = run_staged_data_validation(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                    batch_size=2,
                )

                assert validation_result["total_records_checked"] == 2
                assert validation_result["total_rejected"] == 1
                assert (
                    validation_result["validation_failures"][0][
                        "source_row_number"
                    ]
                    == 2
                )

                # 4. Load only valid records into the target table.
                loaded_count = load_staged_records(
                    connection=connection,
                    contract=region_contract,
                    migration_run_id=test_run_id,
                )

                assert loaded_count == 1

                # 5. Verify the valid record reached the target.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            r_regionkey,
                            r_name,
                            r_comment
                        FROM tpch.region
                        WHERE r_regionkey = %s
                        """,
                        (valid_region_key,),
                    )

                    loaded_record = cursor.fetchone()

                assert loaded_record is not None
                assert loaded_record[0] == valid_region_key
                assert loaded_record[1].strip() == "TEST REGION"
                assert loaded_record[2] == "Valid test record"

                # 6. Verify the rejected record did not reach the target.
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT COUNT(*)
                        FROM tpch.region
                        WHERE r_name = %s
                        """,
                        ("INVALID REGION",),
                    )

                    invalid_record_count = cursor.fetchone()[0]

                assert invalid_record_count == 0

                # 7. Roll back all integration test data.
                raise RuntimeError("Rollback integration test data")

        except RuntimeError as exc:
            assert str(exc) == "Rollback integration test data"
