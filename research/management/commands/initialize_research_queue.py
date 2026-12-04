from django.core.management.base import BaseCommand, CommandError

from research.queue import DATABASE_ENGINE, huey


class Command(BaseCommand):
    help = "Create Workbeam's PostgreSQL Huey queue tables using an admin database role."

    def handle(self, *args, **options):
        if DATABASE_ENGINE != "django.db.backends.postgresql":
            raise CommandError(
                "Research queue schema initialization is only available "
                "when PostgreSQL is configured."
            )

        huey.storage.initialize_schema()
        self.stdout.write(
            self.style.SUCCESS(
                "Workbeam research queue tables and indexes are ready."
            )
        )
