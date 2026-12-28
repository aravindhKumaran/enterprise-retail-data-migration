"""PostgreSQL database connection management."""

import psycopg

from retail_migration.settings import DatabaseSettings


def get_connection() -> psycopg.Connection:
    """Create and return a PostgreSQL database connection."""

    settings = DatabaseSettings.from_env()

    connection = psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname=settings.database,
        user=settings.user,
        password=settings.password,
        sslmode=settings.sslmode,
        connect_timeout=10,
        application_name="retail_migration",
    )

    return connection