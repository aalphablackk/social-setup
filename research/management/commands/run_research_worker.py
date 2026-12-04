from decouple import config
from django.core.management.base import BaseCommand

from research import tasks  # noqa: F401 - registers tasks with Huey.
from research.queue import huey


class Command(BaseCommand):
    help = "Run the Workbeam research background worker."

    def handle(self, *args, **options):
        workers = config("RESEARCH_WORKER_COUNT", default=2, cast=int)
        consumer = huey.create_consumer(
            workers=max(1, workers),
            worker_type="thread",
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Workbeam research worker started with {max(1, workers)} thread(s)."
            )
        )
        consumer.run()
