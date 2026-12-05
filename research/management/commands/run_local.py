import os
import signal
import subprocess
import sys
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Run the Workbeam web server and research worker together "
        "from one terminal."
    )

    def add_arguments(self, parser):
        parser.add_argument("--host", default="127.0.0.1")
        parser.add_argument("--port", default="8000")

    def handle(self, *args, **options):
        base_command = [sys.executable, str(settings.BASE_DIR / "manage.py")]
        environment = os.environ.copy()

        # Keep child processes in their own process group on Windows so
        # this command can shut both down cleanly when the user presses Ctrl+C.
        process_options = {}
        if os.name == "nt":
            process_options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            process_options["start_new_session"] = True

        worker = None
        server = None

        def stop_process(process, label):
            if process is None or process.poll() is not None:
                return
            self.stdout.write(f"Stopping {label}...")
            if os.name == "nt":
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

        try:
            self.stdout.write("Starting the Workbeam research worker...")
            worker = subprocess.Popen(
                base_command + ["run_research_worker"],
                cwd=settings.BASE_DIR,
                env=environment,
                **process_options,
            )

            self.stdout.write("Starting the Workbeam web server...")
            server = subprocess.Popen(
                base_command
                + [
                    "runserver",
                    f"{options['host']}:{options['port']}",
                    "--noreload",
                ],
                cwd=settings.BASE_DIR,
                env=environment,
                **process_options,
            )

            self.stdout.write(
                self.style.SUCCESS(
                    "Workbeam is running. Web server and research worker "
                    "share this terminal. Press Ctrl+C to stop both."
                )
            )
            self.stdout.write(
                f"Open http://{options['host']}:{options['port']}/"
            )

            while True:
                server_code = server.poll()
                worker_code = worker.poll()

                if server_code is not None:
                    raise CommandError(
                        f"The web server exited with code {server_code}."
                    )
                if worker_code is not None:
                    raise CommandError(
                        f"The research worker exited with code {worker_code}."
                    )
                time.sleep(0.5)

        except KeyboardInterrupt:
            self.stdout.write("\nShutting down Workbeam...")
        finally:
            stop_process(server, "web server")
            stop_process(worker, "research worker")
            self.stdout.write(self.style.SUCCESS("Workbeam stopped."))
