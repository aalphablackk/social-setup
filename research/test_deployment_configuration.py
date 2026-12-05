import tempfile
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from research.queue import validate_queue_backend
from setup.logging_config import build_logging_config
from setup.security_config import build_security_settings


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

    def test_production_vercel_defaults_to_secure_cookies_and_https_redirect(self):
        config = build_security_settings(debug=False, vercel=True)

        self.assertEqual(
            config["SECURE_PROXY_SSL_HEADER"],
            ("HTTP_X_FORWARDED_PROTO", "https"),
        )
        self.assertTrue(config["SECURE_SSL_REDIRECT"])
        self.assertTrue(config["SESSION_COOKIE_SECURE"])
        self.assertTrue(config["CSRF_COOKIE_SECURE"])

    def test_local_development_does_not_force_https_or_secure_cookies(self):
        config = build_security_settings(debug=True, vercel=False)

        self.assertIsNone(config["SECURE_PROXY_SSL_HEADER"])
        self.assertFalse(config["SECURE_SSL_REDIRECT"])
        self.assertFalse(config["SESSION_COOKIE_SECURE"])
        self.assertFalse(config["CSRF_COOKIE_SECURE"])

    def test_non_vercel_production_secures_cookies_without_assuming_proxy(self):
        config = build_security_settings(debug=False, vercel=False)

        self.assertIsNone(config["SECURE_PROXY_SSL_HEADER"])
        self.assertFalse(config["SECURE_SSL_REDIRECT"])
        self.assertTrue(config["SESSION_COOKIE_SECURE"])
        self.assertTrue(config["CSRF_COOKIE_SECURE"])
