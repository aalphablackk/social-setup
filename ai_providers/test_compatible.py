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
    def test_groq_retries_without_json_mode_after_json_validate_failed(self, post):
        import requests

        from ai_providers.models import AIUsageRecord

        failed_response = Mock()
        failed_response.json.return_value = {
            "error": {
                "message": "Failed to validate JSON.",
                "code": "json_validate_failed",
            }
        }
        failed_response.raise_for_status.side_effect = requests.HTTPError(
            "Groq JSON validation failed",
            response=failed_response,
        )

        successful_response = Mock()
        successful_response.json.return_value = {
            "choices": [{"message": {"content": '{"answer": "ok"}'}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }
        post.side_effect = [failed_response, successful_response]

        result = OpenAICompatibleProvider("groq").generate_text(
            "Return one JSON object", task_type="content_package"
        )

        self.assertEqual(result, '{"answer": "ok"}')
        self.assertEqual(post.call_count, 2)
        first_payload = post.call_args_list[0].kwargs["json"]
        retry_payload = post.call_args_list[1].kwargs["json"]
        self.assertEqual(first_payload["response_format"], {"type": "json_object"})
        self.assertNotIn("response_format", retry_payload)
        self.assertEqual(first_payload["messages"], retry_payload["messages"])
        self.assertEqual(first_payload["model"], retry_payload["model"])
        self.assertEqual(retry_payload["model"], "test-model")
        self.assertEqual(AIUsageRecord.objects.get().provider, "groq")

    @override_settings(
        OPENROUTER_API_KEY="test-openrouter-key",
        OPENROUTER_BASE_URL="https://openrouter.ai/api/v1",
        OPENROUTER_MODEL="openrouter/free",
    )
    @patch("ai_providers.compatible.requests.post")
    def test_openrouter_does_not_use_groq_json_mode_retry(self, post):
        import requests

        failed_response = Mock()
        failed_response.json.return_value = {
            "error": {"code": "json_validate_failed"}
        }
        failed_response.raise_for_status.side_effect = requests.HTTPError(
            "Invalid JSON", response=failed_response
        )
        post.return_value = failed_response

        with self.assertRaises(requests.HTTPError):
            OpenAICompatibleProvider("openrouter").generate_text("Return JSON")
        post.assert_called_once()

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

    @override_settings(
        OPENROUTER_API_KEY="test-openrouter-key",
        OPENROUTER_BASE_URL="https://openrouter.ai/api/v1",
        OPENROUTER_MODEL="openai/gpt-oss-120b",
        OPENROUTER_FREE_ONLY=True,
    )
    @patch("ai_providers.compatible.requests.post")
    def test_openrouter_rejects_paid_model_before_network_request(self, post):
        with self.assertRaisesMessage(ValueError, "configured for free-only usage"):
            OpenAICompatibleProvider("openrouter").generate_text("Return JSON")
        post.assert_not_called()

    @override_settings(
        OPENROUTER_API_KEY="test-openrouter-key",
        OPENROUTER_BASE_URL="https://openrouter.ai/api/v1",
        OPENROUTER_MODEL="openrouter/free",
        OPENROUTER_FREE_ONLY=True,
    )
    @patch("ai_providers.compatible.requests.post")
    def test_openrouter_allows_free_router_model(self, post):
        response = Mock()
        response.json.return_value = {
            "choices": [{"message": {"content": '{"ok": true}'}}],
            "usage": {},
        }
        post.return_value = response
        result = OpenAICompatibleProvider("openrouter").generate_text("Return JSON")
        self.assertEqual(result, '{"ok": true}')
        post.assert_called_once()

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
