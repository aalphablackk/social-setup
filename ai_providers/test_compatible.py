from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, TestCase, override_settings

from ai_providers.compatible import FreeFirstProvider, OpenAICompatibleProvider


class FreeFirstRoutingTests(SimpleTestCase):
    @patch("ai_providers.compatible.configured_free_candidates", return_value=[])
    def test_no_free_candidate_stops_without_paid_fallback(self, _candidates):
        with self.assertRaisesRegex(RuntimeError, "No verified free text model"):
            FreeFirstProvider().generate_text("{}", model="automatic-free")

    @override_settings(FREE_AI_CROSS_PROVIDER_FALLBACK_ENABLED=True)
    @patch("ai_providers.compatible.OpenAICompatibleProvider")
    @patch("ai_providers.compatible.configured_free_candidates")
    def test_free_provider_failure_falls_through_only_to_another_free_provider(
        self, candidates, adapter_class
    ):
        candidates.return_value = [("groq", "free-model-a"), ("openrouter", "free-model-b")]
        adapter_class.side_effect = [
            SimpleNamespace(generate_text=Mock(side_effect=RuntimeError("quota exhausted"))),
            SimpleNamespace(generate_text=Mock(return_value='{"ok": true}')),
        ]
        result = FreeFirstProvider().generate_text("{}", model="automatic-free")
        self.assertEqual(result, '{"ok": true}')
        self.assertEqual(adapter_class.call_count, 2)
        self.assertEqual(adapter_class.call_args_list[0].args, ("groq",))
        self.assertEqual(adapter_class.call_args_list[1].args, ("openrouter",))


@override_settings(
    GROQ_API_KEY="test-key",
    GROQ_BASE_URL="https://api.groq.com/openai/v1",
    GROQ_MODEL="test-model",
)
class OpenAICompatibleProviderTests(TestCase):
    @patch("ai_providers.compatible.requests.post")
    def test_openai_compatible_response_and_usage_are_recorded(self, post):
        from ai_providers.models import AIUsageRecord

        response = Mock()
        response.json.return_value = {
            "choices": [{"message": {"content": '{"answer": "ok"}'}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
        }
        post.return_value = response

        result = OpenAICompatibleProvider("groq").generate_text(
            "Return JSON", task_type="provider_test"
        )

        self.assertEqual(result, '{"answer": "ok"}')
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["model"], "test-model")
        usage = AIUsageRecord.objects.get()
        self.assertEqual(usage.provider, "groq")
        self.assertEqual(usage.input_tokens, 12)
        self.assertEqual(usage.output_tokens, 8)
        self.assertEqual(usage.total_tokens, 20)

class ProviderModelResolutionTests(SimpleTestCase):
    @override_settings(FREELLMAPI_MODEL="free-router")
    def test_freellmapi_model_uses_double_l_environment_setting(self):
        from ai_providers.factory import get_provider_model_name

        self.assertEqual(get_provider_model_name("freellmapi"), "free-router")



class CompatibleProviderAvailabilityTests(TestCase):
    def setUp(self):
        from ai_providers.models import AIProviderSettings
        AIProviderSettings.objects.create(groq_enabled=True)

    @override_settings(
        GROQ_API_KEY="test-key",
        GROQ_BASE_URL="https://api.groq.com/openai/v1",
        GROQ_MODEL="",
    )
    def test_compatible_provider_is_hidden_when_model_is_missing(self):
        from ai_providers.factory import get_available_providers

        self.assertNotIn("groq", get_available_providers())

    @override_settings(
        GROQ_API_KEY="test-key",
        GROQ_BASE_URL="https://api.groq.com/openai/v1",
        GROQ_MODEL="test-model",
    )
    def test_compatible_provider_is_available_when_endpoint_key_and_model_exist(self):
        from ai_providers.factory import get_available_providers

        self.assertIn("groq", get_available_providers())
