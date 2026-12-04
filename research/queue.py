from pathlib import Path

from django.conf import settings
from huey import PostgresHuey, SqliteHuey


DATABASE_ENGINE = settings.DATABASES["default"]["ENGINE"]

if DATABASE_ENGINE == "django.db.backends.postgresql":
    import psycopg

    def _postgres_queue_connection():
        database = settings.DATABASES["default"]
        return psycopg.connect(
            dbname=database["NAME"],
            user=database.get("USER") or None,
            password=database.get("PASSWORD") or None,
            host=database.get("HOST") or None,
            port=database.get("PORT") or None,
        )

    # Reuse the production PostgreSQL service for the task queue.
    huey = PostgresHuey(
        "workbeam-research",
        connection=_postgres_queue_connection,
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
