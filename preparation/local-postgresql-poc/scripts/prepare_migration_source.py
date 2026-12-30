
"""
Prepare the PostgreSQL source tables for migration.

Adds audit metadata to the eight existing tpch tables without
changing existing business columns, primary keys, or foreign keys.

Safe to rerun: existing audit values are preserved.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

SCHEMA = "tpch"

TABLES = (
    "customer",
    "orders",
    "lineitem",
    "supplier",
    "part",
    "partsupp",
    "nation",
    "region",
)

INITIAL_ACTOR = os.getenv("MIGRATION_SETUP_ACTOR", "migration_setup")
APPLICATION_ACTOR = os.getenv("RETAIL_APP_ACTOR", "retail_app")

TRIGGER_NAME = "trg_set_audit_metadata"

AUDIT_COLUMNS = {
    "created_at": "TIMESTAMPTZ",
    "updated_at": "TIMESTAMPTZ",
    "created_by": "VARCHAR(100)",
    "updated_by": "VARCHAR(100)",
    "is_deleted": "BOOLEAN",
    "deleted_at": "TIMESTAMPTZ",
}

EXPECTED_TYPES = {
    "created_at": "timestamp with time zone",
    "updated_at": "timestamp with time zone",
    "created_by": "character varying",
    "updated_by": "character varying",
    "is_deleted": "boolean",
    "deleted_at": "timestamp with time zone",
}


def get_connection():
    """Create a PostgreSQL connection using environment configuration."""

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return psycopg.connect(database_url)

    connection_config = {
        "host": os.getenv("PGHOST", os.getenv("DB_HOST", "localhost")),
        "port": int(os.getenv("PGPORT", os.getenv("DB_PORT", "5432"))),
        "dbname": os.getenv(
            "PGDATABASE",
            os.getenv("DB_NAME", "retail_legacy"),
        ),
        "user": os.getenv(
            "PGUSER",
            os.getenv("DB_USER", "postgres"),
        ),
    }

    password = os.getenv("PGPASSWORD", os.getenv("DB_PASSWORD"))

    if password:
        connection_config["password"] = password

    return psycopg.connect(**connection_config)


# ---------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------

def validate_configuration() -> None:
    """Validate configuration before connecting to the database."""

    if not INITIAL_ACTOR.strip():
        raise ValueError("MIGRATION_SETUP_ACTOR cannot be empty.")

    if not APPLICATION_ACTOR.strip():
        raise ValueError("RETAIL_APP_ACTOR cannot be empty.")

    if len(INITIAL_ACTOR) > 100:
        raise ValueError(
            "MIGRATION_SETUP_ACTOR cannot exceed 100 characters."
        )

    if len(APPLICATION_ACTOR) > 100:
        raise ValueError(
            "RETAIL_APP_ACTOR cannot exceed 100 characters."
        )


def validate_tables(cursor) -> None:
    """Verify that all expected source tables exist."""

    cursor.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = %s
          AND table_type = 'BASE TABLE'
        """,
        (SCHEMA,),
    )

    existing_tables = {row[0] for row in cursor.fetchall()}
    missing_tables = set(TABLES) - existing_tables

    if missing_tables:
        raise RuntimeError(
            "Missing expected source tables: "
            + ", ".join(sorted(missing_tables))
        )

    print(f"Verified {len(TABLES)} expected source tables.")


def validate_existing_audit_columns(cursor, table: str) -> None:
    """Check existing audit columns for compatible PostgreSQL types."""

    cursor.execute(
        """
        SELECT
            column_name,
            data_type,
            character_maximum_length
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        """,
        (SCHEMA, table),
    )

    existing_columns = {
        row[0]: {
            "data_type": row[1],
            "max_length": row[2],
        }
        for row in cursor.fetchall()
    }

    for column, expected_type in EXPECTED_TYPES.items():
        if column not in existing_columns:
            continue

        actual = existing_columns[column]

        if actual["data_type"] != expected_type:
            raise RuntimeError(
                f"Incompatible type for {SCHEMA}.{table}.{column}: "
                f"expected {expected_type}, found {actual['data_type']}."
            )

        if column in ("created_by", "updated_by"):
            max_length = actual["max_length"]

            if max_length is not None and max_length < 100:
                raise RuntimeError(
                    f"{SCHEMA}.{table}.{column} has length "
                    f"{max_length}; expected at least 100."
                )


# ---------------------------------------------------------------------
# Schema enrichment
# ---------------------------------------------------------------------

def add_audit_columns(cursor, table: str) -> None:
    """Add missing audit columns without replacing existing columns."""

    for column, data_type in AUDIT_COLUMNS.items():
        cursor.execute(
            sql.SQL(
                """
                ALTER TABLE {}.{}
                ADD COLUMN IF NOT EXISTS {} {}
                """
            ).format(
                sql.Identifier(SCHEMA),
                sql.Identifier(table),
                sql.Identifier(column),
                sql.SQL(data_type),
            )
        )



def populate_existing_records(cursor, table: str) -> None:
    """
    Populate missing audit metadata without modifying
    records that already have complete audit metadata.

    Initial timestamps represent migration preparation time,
    not historical record creation time.
    """

    cursor.execute(
        sql.SQL(
            """
            UPDATE {}.{}
            SET
                created_at = COALESCE(created_at, CURRENT_TIMESTAMP),
                updated_at = COALESCE(
                    updated_at,
                    created_at,
                    CURRENT_TIMESTAMP
                ),
                created_by = COALESCE(created_by, %s),
                updated_by = COALESCE(updated_by, %s),
                is_deleted = COALESCE(is_deleted, FALSE)
            WHERE
                created_at IS NULL
                OR updated_at IS NULL
                OR created_by IS NULL
                OR updated_by IS NULL
                OR is_deleted IS NULL
            """
        ).format(
            sql.Identifier(SCHEMA),
            sql.Identifier(table),
        ),
        (INITIAL_ACTOR, INITIAL_ACTOR),
    )


def apply_audit_defaults_and_constraints(cursor, table: str) -> None:
    """Apply defaults and NOT NULL constraints to mandatory audit fields."""

    table_identifier = sql.Identifier(SCHEMA, table)

    cursor.execute(
        sql.SQL(
            """
            ALTER TABLE {}
                ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP,
                ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP,
                ALTER COLUMN is_deleted SET DEFAULT FALSE,
                ALTER COLUMN created_at SET NOT NULL,
                ALTER COLUMN updated_at SET NOT NULL,
                ALTER COLUMN created_by SET NOT NULL,
                ALTER COLUMN updated_by SET NOT NULL,
                ALTER COLUMN is_deleted SET NOT NULL
            """
        ).format(table_identifier)
    )


# ---------------------------------------------------------------------
# Trigger function and triggers
# ---------------------------------------------------------------------

def create_audit_trigger_function(cursor) -> None:
    """
    Create a shared trigger function.

    Applications can identify the actor for a transaction using:

        SET LOCAL retail.actor = 'migration_test';

    If no actor is supplied, APPLICATION_ACTOR is used.
    """

    function_definition = sql.SQL(
        """
        CREATE OR REPLACE FUNCTION {}.set_audit_metadata()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $function$
        DECLARE
            v_actor TEXT;
        BEGIN
            v_actor := COALESCE(
                NULLIF(current_setting('retail.actor', TRUE), ''),
                {}
            );

            IF TG_OP = 'INSERT' THEN
                NEW.created_at := COALESCE(
                    NEW.created_at,
                    CURRENT_TIMESTAMP
                );

                NEW.updated_at := COALESCE(
                    NEW.updated_at,
                    CURRENT_TIMESTAMP
                );

                NEW.created_by := COALESCE(
                    NULLIF(NEW.created_by, ''),
                    v_actor
                );

                NEW.updated_by := COALESCE(
                    NULLIF(NEW.updated_by, ''),
                    v_actor
                );

            ELSE
                -- Creation metadata must remain unchanged.
                NEW.created_at := OLD.created_at;
                NEW.created_by := OLD.created_by;

                NEW.updated_at := clock_timestamp();
                NEW.updated_by := v_actor;
            END IF;

            -- Maintain soft-delete timestamp consistently.
            IF NEW.is_deleted THEN
                NEW.deleted_at := COALESCE(
                    NEW.deleted_at,
                    clock_timestamp()
                );
            ELSE
                NEW.deleted_at := NULL;
            END IF;

            RETURN NEW;
        END;
        $function$;
        """
    ).format(
        sql.Identifier(SCHEMA),
        sql.Literal(APPLICATION_ACTOR),
    )

    cursor.execute(function_definition)


def create_table_trigger(cursor, table: str) -> None:
    """Create the audit trigger for one table."""

    cursor.execute(
        sql.SQL(
            """
            DROP TRIGGER IF EXISTS {} ON {}.{}
            """
        ).format(
            sql.Identifier(TRIGGER_NAME),
            sql.Identifier(SCHEMA),
            sql.Identifier(table),
        )
    )

    cursor.execute(
        sql.SQL(
            """
            CREATE TRIGGER {}
            BEFORE INSERT OR UPDATE ON {}.{}
            FOR EACH ROW
            EXECUTE FUNCTION {}.set_audit_metadata()
            """
        ).format(
            sql.Identifier(TRIGGER_NAME),
            sql.Identifier(SCHEMA),
            sql.Identifier(table),
            sql.Identifier(SCHEMA),
        )
    )


# ---------------------------------------------------------------------
# Verification and reporting
# ---------------------------------------------------------------------

def verify_table(cursor, table: str) -> dict:
    """Verify row count and mandatory audit metadata."""

    cursor.execute(
        sql.SQL(
            """
            SELECT
                COUNT(*) AS total_rows,
                COUNT(*) FILTER (
                    WHERE created_at IS NULL
                       OR updated_at IS NULL
                       OR created_by IS NULL
                       OR updated_by IS NULL
                       OR is_deleted IS NULL
                ) AS incomplete_audit_rows,
                COUNT(*) FILTER (
                    WHERE is_deleted = TRUE
                      AND deleted_at IS NULL
                ) AS invalid_deleted_rows,
                COUNT(*) FILTER (
                    WHERE is_deleted = FALSE
                      AND deleted_at IS NOT NULL
                ) AS invalid_active_rows
            FROM {}.{}
            """
        ).format(
            sql.Identifier(SCHEMA),
            sql.Identifier(table),
        )
    )

    total, incomplete, invalid_deleted, invalid_active = cursor.fetchone()

    if incomplete or invalid_deleted or invalid_active:
        raise RuntimeError(
            f"Audit verification failed for {SCHEMA}.{table}: "
            f"incomplete={incomplete}, "
            f"deleted_without_timestamp={invalid_deleted}, "
            f"active_with_deleted_timestamp={invalid_active}."
        )

    return {
        "table": table,
        "rows": total,
        "audit_columns": len(AUDIT_COLUMNS),
        "status": "PASS",
    }


def verify_triggers(cursor) -> None:
    """Verify that every expected table has an enabled audit trigger."""

    cursor.execute(
        """
        SELECT
            c.relname,
            t.tgname,
            t.tgenabled
        FROM pg_trigger t
        JOIN pg_class c
            ON c.oid = t.tgrelid
        JOIN pg_namespace n
            ON n.oid = c.relnamespace
        WHERE n.nspname = %s
          AND t.tgname = %s
          AND NOT t.tgisinternal
        """,
        (SCHEMA, TRIGGER_NAME),
    )

    trigger_results = {
        row[0]: {
            "trigger_name": row[1],
            "status": row[2],
        }
        for row in cursor.fetchall()
    }

    missing_tables = set(TABLES) - set(trigger_results)

    if missing_tables:
        raise RuntimeError(
            "Missing audit triggers on: "
            + ", ".join(sorted(missing_tables))
        )

    disabled_tables = [
        table
        for table, result in trigger_results.items()
        if result["status"] != "O"
    ]

    if disabled_tables:
        raise RuntimeError(
            "Audit triggers are not enabled for normal operations on: "
            + ", ".join(sorted(disabled_tables))
        )

    print(f"Verified {len(TABLES)} enabled audit triggers.")


def print_report(results: list[dict], database_name: str) -> None:
    """Print a concise execution report."""

    print("\n" + "=" * 65)
    print("POSTGRESQL SOURCE PREPARATION REPORT")
    print("=" * 65)

    print(f"{'Table':<15}{'Rows':>12}{'Audit Columns':>18}{'Status':>12}")
    print("-" * 65)

    total_rows = 0

    for result in results:
        total_rows += result["rows"]

        print(
            f"{result['table']:<15}"
            f"{result['rows']:>12,}"
            f"{result['audit_columns']:>18}"
            f"{result['status']:>12}"
        )

    print("-" * 65)
    print(f"{'TOTAL':<15}{total_rows:>12,}")
    print("=" * 65)

    print("\nAudit metadata:")
    for column in AUDIT_COLUMNS:
        print(f"  - {column}")

    print(f"\nInitial audit actor : {INITIAL_ACTOR}")
    print(f"Application actor   : {APPLICATION_ACTOR}")
    print(f"Database            : {database_name}")
    print(f"Database schema     : {SCHEMA}")
    print("Trigger verification: PASS")
    print("Result              : SUCCESS")


# ---------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------

def main() -> int:
    print("=" * 65)
    print("RETAIL DATA PLATFORM - SOURCE PREPARATION")
    print("=" * 65)

    print(f"Project root: {PROJECT_ROOT}")
    print(f"Environment file: {ENV_FILE}")
    print(f"Schema: {SCHEMA}")

    try:
        validate_configuration()

        with get_connection() as connection:
            with connection.cursor() as cursor:

                cursor.execute("SELECT current_database()")
                database_name = cursor.fetchone()[0]

                # Use the migration preparation actor for this transaction.
                cursor.execute(
                    "SELECT set_config('retail.actor', %s, TRUE)",
                    (INITIAL_ACTOR,),
                )

                validate_tables(cursor)

                # Verify existing audit columns before making changes.
                for table in TABLES:
                    validate_existing_audit_columns(cursor, table)

                print("\nAdding audit metadata...")

                for table in TABLES:
                    print(f"  Preparing {SCHEMA}.{table}...")

                    add_audit_columns(cursor, table)
                    populate_existing_records(cursor, table)
                    apply_audit_defaults_and_constraints(cursor, table)

                print("\nCreating shared audit trigger function...")
                create_audit_trigger_function(cursor)

                print("Creating table triggers...")

                for table in TABLES:
                    create_table_trigger(cursor, table)

                print("\nVerifying enriched tables...")

                results = [
                    verify_table(cursor, table)
                    for table in TABLES
                ]

                print("\nVerifying audit triggers...")
                verify_triggers(cursor)

            # Commit only after all operations and verifications succeed.

        print_report(results, database_name)
        return 0

    except Exception as exc:
        print("\nSOURCE PREPARATION FAILED")
        print(f"Reason: {exc}")
        print("Database transaction was rolled back.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
