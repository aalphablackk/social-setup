from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings
from google.genai import errors

from ai_providers.services import GeminiProvider

# Create your tests here.

@override_settings(
    GEMINI_API_KEY="test-key",
    GEMINI_MODEL="gemini-3.8-flash",
)
class GeminiProviderTests(SimpleTestCase):

    @patch("ai_providers.services.genai.Client")
    def test_successful_response_returns_text(self, client_class):
        client = client_class.return_value
        client.models.generate_content.return_value = Mock(
            text="  Generated research summary  "
        )

        provider = GeminiProvider()
        result = provider.generate_text("Test prompt")

        self.assertEqual(result, "Generated research summary")
        client.models.generate_content.assert_called_once()

    @patch("ai_providers.services.time.sleep")
    @patch("ai_providers.services.genai.Client")
    def test_server_error_is_retried(
        self, client_class, sleep_mock
    ):
        client = client_class.return_value
        client.models.generate_content.side_effect = [
            errors.ServerError(
                503,
                {"error": {"message": "Temporarily unavailable"}},
            ),
            Mock(text="Recovered response"),
        ]

        provider = GeminiProvider()
        result = provider.generate_text("Test prompt")

        self.assertEqual(result, "Recovered response")
        self.assertEqual(
            client.models.generate_content.call_count, 2
        )
        sleep_mock.assert_called_once_with(1)

        
    @override_settings(GEMINI_FALLBACK_MODEL="")
    @patch("ai_providers.services.time.sleep")
    @patch("ai_providers.services.genai.Client")
    def test_repeated_server_errors_eventually_raise(
        self, client_class, sleep_mock
    ):
        client = client_class.return_value
        client.models.generate_content.side_effect = (
            errors.ServerError(
                503,
                {"error": {"message": "Temporarily unavailable"}},
            )
        )

        provider = GeminiProvider()

        with self.assertRaises(errors.ServerError):
            provider.generate_text("Test prompt")

        self.assertEqual(
            client.models.generate_content.call_count,
            GeminiProvider.MAX_ATTEMPTS,
        )
        self.assertEqual(sleep_mock.call_count, 2)


    @patch("ai_providers.services.time.sleep")
    @patch("ai_providers.services.genai.Client")
    def test_rate_limit_error_is_not_retried(
        self, client_class, sleep_mock
    ):
        client = client_class.return_value
        client.models.generate_content.side_effect = (
            errors.ClientError(
                429,
                {"error": {"message": "Rate limit exceeded"}},
            )
        )

        provider = GeminiProvider()

        with self.assertRaises(errors.ClientError):
            provider.generate_text("Test prompt")

        client.models.generate_content.assert_called_once()
        sleep_mock.assert_not_called()
    
    @override_settings(GEMINI_FALLBACK_MODEL="fallback-test-model")
    @patch("ai_providers.services.time.sleep")
    @patch("ai_providers.services.genai.Client")
    def test_server_errors_trigger_fallback_model(
        self, client_class, sleep_mock
    ):
        client = client_class.return_value
        client.models.generate_content.side_effect = [
            errors.ServerError(
                503, {"error": {"message": "Unavailable"}}
            ),
            errors.ServerError(
                503, {"error": {"message": "Unavailable"}}
            ),
            errors.ServerError(
                503, {"error": {"message": "Unavailable"}}
            ),
            Mock(text='{"result": "fallback worked"}'),
        ]

        provider = GeminiProvider()
        result = provider.generate_text("Test prompt")

        self.assertEqual(
            result, '{"result": "fallback worked"}'
        )
        self.assertEqual(
            client.models.generate_content.call_count, 4
        )

        calls = client.models.generate_content.call_args_list
        self.assertEqual(
            calls[0].kwargs["model"], "gemini-3.8-flash"
        )
        self.assertEqual(
            calls[3].kwargs["model"], "fallback-test-model"
        )
        self.assertEqual(sleep_mock.call_count, 2)

    @override_settings(GEMINI_FALLBACK_MODEL="")
    @patch("ai_providers.services.time.sleep")
    @patch("ai_providers.services.genai.Client")
    def test_fallback_is_skipped_when_not_configured(
        self, client_class, sleep_mock
    ):
        client = client_class.return_value
        client.models.generate_content.side_effect = (
            errors.ServerError(
                503, {"error": {"message": "Unavailable"}}
            )
        )

        provider = GeminiProvider()

        with self.assertRaises(errors.ServerError):
            provider.generate_text("Test prompt")

        self.assertEqual(
            client.models.generate_content.call_count, 3
        )

