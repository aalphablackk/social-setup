from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from google.genai import errors

from ai_providers.models import AIUsageRecord
from ai_providers.services import GeminiProvider, OpenAIProvider


@override_settings(
    GEMINI_API_KEY="test-key",
    GEMINI_MODEL="gemini-3.8-flash",
    GEMINI_FALLBACK_MODEL="",
    GEMINI_INPUT_COST_PER_MILLION="2.0",
    GEMINI_CACHED_INPUT_COST_PER_MILLION="0.5",
    GEMINI_OUTPUT_COST_PER_MILLION="4.0",
)
class GeminiProviderTests(TestCase):
    @patch("ai_providers.services.genai.Client")
    def test_successful_response_returns_text(self, client_class):
        client = client_class.return_value
        client.models.generate_content.return_value = Mock(
            text="  Generated research summary  ",
            usage_metadata=SimpleNamespace(
                prompt_token_count=120,
                cached_content_token_count=20,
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
        self.assertEqual(usage.cached_input_tokens, 20)
        self.assertEqual(usage.output_tokens, 80)
        self.assertEqual(usage.total_tokens, 200)
        self.assertEqual(str(usage.estimated_cost_usd), "0.00053000")

    @patch("ai_providers.services.genai.Client")
    def test_cost_is_not_estimated_without_cached_token_breakdown(
        self,
        client_class,
    ):
        client = client_class.return_value
        client.models.generate_content.return_value = Mock(
            text="Generated response",
            usage_metadata=SimpleNamespace(
                prompt_token_count=100,
                candidates_token_count=50,
                total_token_count=150,
            ),
        )

        GeminiProvider().generate_text("Test prompt")

        usage = AIUsageRecord.objects.get()
        self.assertIsNone(usage.cached_input_tokens)
        self.assertIsNone(usage.estimated_cost_usd)

    @override_settings(GEMINI_CACHED_INPUT_COST_PER_MILLION=None)
    @patch("ai_providers.services.genai.Client")
    def test_cost_is_not_estimated_when_cached_rate_is_missing(self, client_class):
        client = client_class.return_value
        client.models.generate_content.return_value = Mock(
            text="Generated response",
            usage_metadata=SimpleNamespace(
                prompt_token_count=100,
                cached_content_token_count=25,
                candidates_token_count=50,
                total_token_count=150,
            ),
        )

        GeminiProvider().generate_text("Test prompt")

        usage = AIUsageRecord.objects.get()
        self.assertEqual(usage.cached_input_tokens, 25)
        self.assertIsNone(usage.estimated_cost_usd)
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
    def test_pinned_model_does_not_silently_switch_models(self, client_class):
        client = client_class.return_value
        client.models.generate_content.side_effect = errors.ServerError(
            503,
            {"error": {"message": "Unavailable"}},
        )

        with self.assertRaises(errors.ServerError):
            GeminiProvider().generate_text("Test prompt", model="pinned-model")

        client.models.generate_content.assert_called_once()
        self.assertEqual(
            client.models.generate_content.call_args.kwargs["model"],
            "pinned-model",
        )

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
                usage_metadata=SimpleNamespace(
                    prompt_token_count=90,
                    cached_content_token_count=0,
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


@override_settings(
    OPENAI_API_KEY="test-key",
    OPENAI_MODEL="gpt-5.6",
    OPENAI_INPUT_COST_PER_MILLION="10.0",
    OPENAI_CACHED_INPUT_COST_PER_MILLION="1.0",
    OPENAI_OUTPUT_COST_PER_MILLION="20.0",
)
class OpenAIProviderTests(TestCase):
    @patch("ai_providers.services.OpenAI")
    def test_successful_response_records_usage_for_research_run(
        self,
        openai_class,
    ):
        from django.contrib.auth import get_user_model
        from research.models import ResearchRun, ResearchSession

        user = get_user_model().objects.create_user(
            username="openai_usage_test",
            password="test-password",
        )
        session = ResearchSession.objects.create(
            created_by=user,
            title="OpenAI usage test",
            research_brief="Verify provider usage tracking.",
        )
        run = ResearchRun.objects.create(
            session=session,
            provider="openai",
            depth=ResearchSession.Depth.DEEP,
        )

        client = openai_class.return_value
        client.responses.create.return_value = Mock(
            output_text="  Generated research summary  ",
            usage=SimpleNamespace(
                input_tokens=100,
                input_tokens_details=SimpleNamespace(cached_tokens=25),
                output_tokens=50,
                total_tokens=175,
            ),
        )

        result = OpenAIProvider().generate_text(
            "Test prompt",
            task_type="research_analysis",
            research_run=run,
        )

        self.assertEqual(result, "Generated research summary")
        client.responses.create.assert_called_once()
        request = client.responses.create.call_args.kwargs
        self.assertEqual(request["model"], "gpt-5.6")
        self.assertEqual(request["input"], "Test prompt")
        self.assertEqual(
            request["text"]["format"]["type"],
            "json_object",
        )

        usage = AIUsageRecord.objects.get()
        self.assertEqual(usage.provider, "openai")
        self.assertEqual(usage.model_name, "gpt-5.6")
        self.assertEqual(usage.task_type, "research_analysis")
        self.assertEqual(usage.research_run, run)
        self.assertEqual(usage.input_tokens, 100)
        self.assertEqual(usage.cached_input_tokens, 25)
        self.assertEqual(usage.output_tokens, 50)
        self.assertEqual(usage.total_tokens, 175)
        self.assertEqual(str(usage.estimated_cost_usd), "0.00177500")



@override_settings(
    GROQ_API_KEY="test-groq-key",
    GROQ_BASE_URL="https://api.groq.com/openai/v1",
    GROQ_MODEL="llama-test",
    OPENROUTER_API_KEY="test-openrouter-key",
    OPENROUTER_BASE_URL="https://openrouter.ai/api/v1",
    OPENROUTER_MODEL="openrouter/free",
    OPENROUTER_FREE_ONLY=True,
)
class OpenAICompatibleProviderTests(TestCase):
    @patch("ai_providers.services.OpenAI")
    def test_groq_uses_chat_completions_and_records_usage(self, openai_class):
        from ai_providers.services import GroqProvider

        client = openai_class.return_value
        client.chat.completions.create.return_value = Mock(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))],
            usage=SimpleNamespace(prompt_tokens=120, completion_tokens=40, total_tokens=160),
        )
        result = GroqProvider().generate_text("Return JSON", task_type="content_package")
        self.assertEqual(result, '{"ok": true}')
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "llama-test")
        self.assertEqual(request["response_format"], {"type": "json_object"})
        usage = AIUsageRecord.objects.get()
        self.assertEqual(usage.provider, "groq")
        self.assertEqual(usage.model_name, "llama-test")
        self.assertEqual(usage.input_tokens, 120)
        self.assertEqual(usage.output_tokens, 40)
        self.assertEqual(usage.total_tokens, 160)

    @patch("ai_providers.services.OpenAI")
    def test_groq_retries_without_json_mode_after_json_validation_failure(self, openai_class):
        from ai_providers.services import GroqProvider

        class JsonValidationError(Exception):
            code = "json_validate_failed"

        client = openai_class.return_value
        client.chat.completions.create.side_effect = [
            JsonValidationError("Constrained JSON validation failed"),
            Mock(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))],
                usage=SimpleNamespace(prompt_tokens=12, completion_tokens=8, total_tokens=20),
            ),
        ]

        result = GroqProvider().generate_text(
            "Return one valid JSON object.",
            task_type="content_package",
        )

        self.assertEqual(result, '{"ok": true}')
        self.assertEqual(client.chat.completions.create.call_count, 2)
        first_request, retry_request = [
            call.kwargs for call in client.chat.completions.create.call_args_list
        ]
        self.assertEqual(first_request["response_format"], {"type": "json_object"})
        self.assertNotIn("response_format", retry_request)
        self.assertEqual(retry_request["model"], "llama-test")
        self.assertEqual(AIUsageRecord.objects.get().provider, "groq")

    @patch("ai_providers.services.OpenAI")
    def test_openrouter_does_not_retry_groq_specific_json_validation_failure(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        class JsonValidationError(Exception):
            code = "json_validate_failed"

        client = openai_class.return_value
        client.chat.completions.create.side_effect = JsonValidationError("Invalid JSON")
        with self.assertRaises(JsonValidationError):
            OpenRouterProvider().generate_text("Return JSON")
        client.chat.completions.create.assert_called_once()

    @patch("ai_providers.services.OpenAI")
    def test_openrouter_uses_free_router_and_its_configured_endpoint(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        client = openai_class.return_value
        client.chat.completions.create.return_value = Mock(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ideas": []}'))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20, total_tokens=30),
        )
        result = OpenRouterProvider().generate_text("Return JSON")
        self.assertEqual(result, '{"ideas": []}')
        openai_class.assert_called_once_with(
            api_key="test-openrouter-key",
            base_url="https://openrouter.ai/api/v1",
            max_retries=0,
        )
        self.assertEqual(client.chat.completions.create.call_args.kwargs["model"], "openrouter/free")
        self.assertEqual(AIUsageRecord.objects.get().provider, "openrouter")

    @patch("ai_providers.services.OpenAI")
    def test_openrouter_rejects_paid_configured_model_before_api_call(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        with override_settings(OPENROUTER_MODEL="openai/gpt-oss-120b"):
            with self.assertRaisesMessage(ValueError, "configured for free-only usage"):
                OpenRouterProvider().generate_text("Return JSON")

        openai_class.return_value.chat.completions.create.assert_not_called()
        self.assertFalse(AIUsageRecord.objects.exists())

    @patch("ai_providers.services.OpenAI")
    def test_openrouter_rejects_paid_pinned_model_before_api_call(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        with self.assertRaisesMessage(ValueError, "configured for free-only usage"):
            OpenRouterProvider().generate_text(
                "Return JSON",
                model="openai/gpt-oss-120b",
            )

        openai_class.return_value.chat.completions.create.assert_not_called()
        self.assertFalse(AIUsageRecord.objects.exists())

    @patch("ai_providers.services.OpenAI")
    def test_openrouter_accepts_explicit_free_variant(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        client = openai_class.return_value
        client.chat.completions.create.return_value = Mock(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"free": true}'))],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        )
        OpenRouterProvider().generate_text(
            "Return JSON",
            model="meta-llama/llama-3.2-3b-instruct:free",
        )
        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["model"],
            "meta-llama/llama-3.2-3b-instruct:free",
        )

    @patch("ai_providers.services.OpenAI")
    def test_paid_model_is_allowed_only_when_free_only_is_explicitly_disabled(self, openai_class):
        from ai_providers.services import OpenRouterProvider

        with override_settings(OPENROUTER_FREE_ONLY=False):
            client = openai_class.return_value
            client.chat.completions.create.return_value = Mock(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"paid": true}'))],
                usage=None,
            )
            OpenRouterProvider().generate_text(
                "Return JSON",
                model="openai/gpt-oss-120b",
            )

        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["model"],
            "openai/gpt-oss-120b",
        )

    @override_settings(GROQ_API_KEY="")
    def test_missing_provider_key_fails_clearly(self):
        from ai_providers.services import GroqProvider
        with self.assertRaisesMessage(ValueError, "GROQ_API_KEY is not configured"):
            GroqProvider()

    @patch("ai_providers.services.OpenAI")
    def test_empty_compatible_provider_response_is_rejected(self, openai_class):
        from ai_providers.services import GroqProvider
        openai_class.return_value.chat.completions.create.return_value = Mock(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  "))],
            usage=None,
        )
        with self.assertRaisesMessage(ValueError, "groq returned an empty response"):
            GroqProvider().generate_text("Return JSON")
        self.assertFalse(AIUsageRecord.objects.exists())
