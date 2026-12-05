import tempfile
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from research.queue import validate_queue_backend
from setup.logging_config import build_logging_config


class DeploymentConfigurationTests(SimpleTestCase):
    def test_vercel_logging_uses_console_without_writing_to_app_filesystem(self):
        with tempfile.TemporaryDirectory() as directory:
            config = build_logging_config(directory, vercel=True)

            self.assertEqual(set(config["handlers"]), {"console"})
            self.assertEqual(
                config["loggers"]["research.services.run"]["handlers"],
                ["console"],
            )
            self.assertFalse((Path(directory) / "logs").exists())

    def test_local_logging_keeps_rotating_file_handler(self):
        with tempfile.TemporaryDirectory() as directory:
            config = build_logging_config(directory)

            self.assertEqual(
                set(config["handlers"]),
                {"console", "file"},
            )
            self.assertTrue(
                (Path(directory) / "logs").is_dir()
            )
            self.assertTrue(
                config["handlers"]["file"]["filename"].endswith(
                    "workbeam.log"
                )
            )

    def test_production_rejects_non_postgresql_queue(self):
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "Production research workers require PostgreSQL queue storage.",
        ):
            validate_queue_backend("django.db.backends.mysql", allow_sqlite=False)

    def test_local_development_allows_sqlite_queue(self):
        validate_queue_backend("django.db.backends.mysql", allow_sqlite=True)

    def test_production_allows_postgresql_queue(self):
        validate_queue_backend(
            "django.db.backends.postgresql",
            allow_sqlite=False,
        )
