from unittest import TestCase
from unittest.mock import Mock

from google.genai import errors

from research.services.run import get_user_friendly_error


class UserFriendlyErrorTests(TestCase):

    def test_503_returns_temporary_unavailability_message(self):
        exc = RuntimeError("503 Service Unavailable")

        self.assertIn(
            "temporarily unavailable",
            get_user_friendly_error(exc),
        )

    def test_429_returns_rate_limit_message(self):
        exc = RuntimeError("429 RESOURCE_EXHAUSTED")

        self.assertIn(
            "usage limit",
            get_user_friendly_error(exc),
        )

    def test_unexpected_error_returns_generic_message(self):
        exc = RuntimeError("Unexpected failure")

        self.assertIn(
            "unexpected error",
            get_user_friendly_error(exc),
        )
    def test_gemini_authentication_error_returns_config_message(self):
        exc = errors.ClientError(
            401,
            {"error": {"message": "Unauthorized"}},
        )

        message = get_user_friendly_error(exc)

        self.assertIn(
            "could not authorize",
            message,
        )