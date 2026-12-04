from pathlib import Path

from django.conf import settings
from huey import PostgresHuey, SqliteHuey


DATABASE_ENGINE = settings.DATABASES["default"]["ENGINE"]

if DATABASE_ENGINE == "django.db.backends.postgresql":
    import psycopg

    def _postgres_queue_connection():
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

    # Reuse the production PostgreSQL service for the task queue.
    huey = PostgresHuey(
        "workbeam-research",
        connection=_postgres_queue_connection,
        # Prisma Postgres application traffic uses a transaction pooler.
        # LISTEN/NOTIFY requires session affinity, so use Huey polling.
        blocking=False,
        # Provision queue tables explicitly with the direct/admin database
        # role; web and worker runtime roles should not need CREATE privilege.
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
