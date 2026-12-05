from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from huey import PostgresHuey, SqliteHuey


DATABASE_ENGINE = settings.DATABASES["default"]["ENGINE"]


def validate_queue_backend(database_engine, allow_sqlite):
    """Prevent production from silently using a non-durable local queue."""
    if (
        database_engine != "django.db.backends.postgresql"
        and not allow_sqlite
    ):
        raise ImproperlyConfigured(
            "Production research workers require PostgreSQL queue storage. "
            "Configure DATABASE_URL or DATABASE_URL_POOLED; SQLite is for "
            "local DEBUG=True development only."
        )


validate_queue_backend(DATABASE_ENGINE, settings.WORKBEAM_ALLOW_SQLITE_QUEUE)


def _postgres_queue_connection():
    import psycopg

    database = settings.DATABASES["default"]
    allowed_options = {
        "sslmode",
        "sslrootcert",
        "sslcert",
        "sslkey",
        "connect_timeout",
        "application_name",
        "options",
        "hostaddr",
        "target_session_attrs",
        "channel_binding",
    }
    connection_options = {
        key: value
        for key, value in database.get("OPTIONS", {}).items()
        if key in allowed_options
    }
    return psycopg.connect(
        dbname=database["NAME"],
        user=database.get("USER") or None,
        password=database.get("PASSWORD") or None,
        host=database.get("HOST") or None,
        port=database.get("PORT") or None,
        **connection_options,
    )


if DATABASE_ENGINE == "django.db.backends.postgresql":
    # Reuse the production PostgreSQL service for the task queue.
    # Queue tables are provisioned explicitly with an admin role; the web
    # and worker runtime roles need DML privileges, not schema CREATE rights.
    huey = PostgresHuey(
        "workbeam-research",
        connection=_postgres_queue_connection,
        # Prisma Postgres application traffic uses a transaction pooler.
        # LISTEN/NOTIFY requires session affinity, so use Huey polling.
        blocking=False,
        create_tables=False,
        table_prefix="workbeam_research",
    )
else:
    # Local MySQL development uses a durable SQLite queue file. This keeps
    # local setup simple and works on Windows without a Redis service.
    queue_path = Path(settings.BASE_DIR) / "logs" / "research-queue.db"
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    huey = SqliteHuey(
        "workbeam-research",
        filename=str(queue_path),
        fsync=True,
    )
