from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from google.genai import errors

from ai_providers.models import AIUsageRecord
from ai_providers.services import GeminiProvider


@override_settings(
    GEMINI_API_KEY="test-key",
    GEMINI_MODEL="gemini-3.8-flash",
    GEMINI_FALLBACK_MODEL="",
    GEMINI_INPUT_COST_PER_MILLION="2.0",
    GEMINI_OUTPUT_COST_PER_MILLION="4.0",
)
class GeminiProviderTests(TestCase):
    @patch("ai_providers.services.genai.Client")
    def test_successful_response_returns_text(self, client_class):
        client = client_class.return_value
        client.models.generate_content.return_value = Mock(
            text="  Generated research summary  ",
            usage_metadata=Mock(
                prompt_token_count=120,
                candidates_token_count=80,
                total_token_count=200,
            ),
        )

        provider = GeminiProvider()
        result = provider.generate_text(
            "Test prompt",
            task_type="research_planning",
        )

        self.assertEqual(result, "Generated research summary")
        client.models.generate_content.assert_called_once()
        usage = AIUsageRecord.objects.get()
        self.assertEqual(usage.provider, "gemini")
        self.assertEqual(usage.model_name, "gemini-3.8-flash")
        self.assertEqual(usage.task_type, "research_planning")
        self.assertEqual(usage.input_tokens, 120)
        self.assertEqual(usage.output_tokens, 80)
        self.assertEqual(usage.total_tokens, 200)
        self.assertEqual(str(usage.estimated_cost_usd), "0.00056000")

    @patch("ai_providers.services.genai.Client")
    def test_server_error_is_not_retried_inside_provider(self, client_class):
        client = client_class.return_value
        client.models.generate_content.side_effect = errors.ServerError(
            503,
            {"error": {"message": "Temporarily unavailable"}},
        )

        provider = GeminiProvider()
        with self.assertRaises(errors.ServerError):
            provider.generate_text("Test prompt")

        client.models.generate_content.assert_called_once()
        self.assertFalse(AIUsageRecord.objects.exists())

    @override_settings(GEMINI_FALLBACK_MODEL="fallback-test-model")
    @patch("ai_providers.services.genai.Client")
    def test_configured_fallback_is_attempted_once(self, client_class):
        client = client_class.return_value
        client.models.generate_content.side_effect = [
            errors.ServerError(
                503,
                {"error": {"message": "Unavailable"}},
            ),
            Mock(
                text='{"result": "fallback worked"}',
                usage_metadata=Mock(
                    prompt_token_count=90,
                    candidates_token_count=30,
                    total_token_count=120,
                ),
            ),
        ]

        result = GeminiProvider().generate_text("Test prompt")

        self.assertEqual(result, '{"result": "fallback worked"}')
        self.assertEqual(client.models.generate_content.call_count, 2)
        calls = client.models.generate_content.call_args_list
        self.assertEqual(calls[0].kwargs["model"], "gemini-3.8-flash")
        self.assertEqual(calls[1].kwargs["model"], "fallback-test-model")
        self.assertEqual(AIUsageRecord.objects.get().model_name, "fallback-test-model")
