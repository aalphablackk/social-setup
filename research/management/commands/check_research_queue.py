import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from huey import PostgresHuey

from research.queue import DATABASE_ENGINE, _postgres_queue_connection


class Command(BaseCommand):
    help = "Verify PostgreSQL Huey queue CRUD permissions without using the live worker queue."

    def handle(self, *args, **options):
        if DATABASE_ENGINE != "django.db.backends.postgresql":
            raise CommandError(
                "Research queue smoke checks require PostgreSQL."
            )

        probe = PostgresHuey(
            f"workbeam-queue-smoke-{uuid.uuid4().hex[:12]}",
            connection=_postgres_queue_connection,
            blocking=False,
            create_tables=False,
            table_prefix="workbeam_research",
        )
        storage = probe.storage
        marker = uuid.uuid4().hex.encode("ascii")
        now = timezone.now()

        try:
            storage.enqueue(marker)
            if storage.dequeue() != marker:
                raise CommandError("PostgreSQL queue enqueue/dequeue failed.")

            storage.put_data(b"smoke-key", marker)
            if storage.peek_data(b"smoke-key") != marker:
                raise CommandError("PostgreSQL queue result-store write/read failed.")
            if storage.pop_data(b"smoke-key") != marker:
                raise CommandError("PostgreSQL queue result-store delete failed.")

            if storage.incr(b"smoke-counter") != 1:
                raise CommandError("PostgreSQL queue counter write failed.")
            storage.delete_counter(b"smoke-counter")

            storage.add_to_schedule(marker, now)
            scheduled = storage.read_schedule(now + timedelta(seconds=1))
            if marker not in scheduled:
                raise CommandError("PostgreSQL queue schedule write/read failed.")
        finally:
            try:
                storage.flush_all()
            finally:
                storage.close()

        self.stdout.write(
            self.style.SUCCESS(
                "PostgreSQL Huey queue CRUD smoke check passed."
            )
        )
