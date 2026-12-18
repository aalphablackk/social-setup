import base64
import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from ai_providers.factory import (
    get_ai_image_provider, get_image_model_name, get_available_image_providers,
)
from ai_providers.models import AIProviderSettings
from ai_providers.image_services import (
    AutoFreeImageProvider, CloudflareImageProvider, PollinationsImageProvider, StableHordeImageProvider,
    _read_bounded_response,
)
from ai_providers.services import GeminiImageProvider, OpenAIImageProvider


User = get_user_model()


@override_settings(GEMINI_API_KEY="gemini-test-key", GEMINI_IMAGE_MODEL="gemini-image-test")
class GeminiImageProviderTests(TestCase):
    @patch("ai_providers.services.genai.Client")
    def test_gemini_image_adapter_returns_decoded_png_bytes(self, client_class):
        image_bytes = b"png-image-bytes"
        interaction = SimpleNamespace(
            output_image=SimpleNamespace(data=base64.b64encode(image_bytes).decode("ascii"))
        )
        client = client_class.return_value
        client.interactions.create.return_value = interaction

        provider = GeminiImageProvider()
        result = provider.generate_image("A clean editorial background")

        self.assertEqual(result, image_bytes)
        client.interactions.create.assert_called_once_with(
            model="gemini-image-test",
            input="A clean editorial background",
            response_format={
                "type": "image",
                "mime_type": "image/png",
                "aspect_ratio": "4:5",
                "image_size": "1K",
            },
        )

    @patch("ai_providers.services.genai.Client")
    def test_gemini_adapter_rejects_missing_image_payload(self, client_class):
        client_class.return_value.interactions.create.return_value = SimpleNamespace(
            output_image=None
        )
        provider = GeminiImageProvider()
        with self.assertRaises(ValueError):
            provider.generate_image("Create artwork")


@override_settings(OPENAI_API_KEY="openai-test-key", OPENAI_IMAGE_MODEL="openai-image-test")
class OpenAIImageProviderTests(TestCase):
    @patch("ai_providers.services.OpenAI")
    def test_openai_image_adapter_returns_decoded_png_bytes(self, client_class):
        image_bytes = b"png-image-bytes"
        client = client_class.return_value
        client.images.generate.return_value = SimpleNamespace(
            data=[SimpleNamespace(b64_json=base64.b64encode(image_bytes).decode("ascii"))]
        )

        provider = OpenAIImageProvider()
        result = provider.generate_image("A clean editorial background")

        self.assertEqual(result, image_bytes)
        client.images.generate.assert_called_once_with(
            model="openai-image-test",
            prompt="A clean editorial background",
            size="1024x1536",
            quality="medium",
            output_format="png",
        )

    @patch("ai_providers.services.OpenAI")
    def test_openai_adapter_rejects_empty_image_response(self, client_class):
        client_class.return_value.images.generate.return_value = SimpleNamespace(data=[])
        provider = OpenAIImageProvider()
        with self.assertRaises(ValueError):
            provider.generate_image("Create artwork")


class ImageProviderFactoryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="image-provider-user", password="pass12345")

    @override_settings(GEMINI_API_KEY="gemini-test-key", GEMINI_IMAGE_MODEL="gemini-image-test")
    def test_gemini_image_model_and_provider_are_resolved_without_fallback(self):
        provider = get_ai_image_provider(
            provider_name="gemini",
            user=self.user,
            operation="carousel_visuals",
        )
        self.assertIsInstance(provider, GeminiImageProvider)
        self.assertEqual(get_image_model_name("gemini"), "gemini-image-test")

    @override_settings(GEMINI_API_KEY="", OPENAI_API_KEY="openai-test-key")
    def test_disabled_or_unconfigured_provider_is_not_silently_replaced(self):
        settings = AIProviderSettings.objects.create(
            gemini_enabled=False,
            openai_enabled=True,
            default_provider=AIProviderSettings.Provider.OPENAI,
            default_image_provider=AIProviderSettings.ImageProvider.OPENAI,
        )
        with self.assertRaises(ValueError):
            get_ai_image_provider(
                provider_name="gemini",
                user=self.user,
                operation="carousel_visuals",
            )
        self.assertFalse(settings.gemini_enabled)



class HostedImageProviderTests(TestCase):
    def setUp(self):
        self.provider_settings = AIProviderSettings.objects.create()

    @override_settings(
        CLOUDFLARE_ACCOUNT_ID="account",
        CLOUDFLARE_API_TOKEN="token",
        CLOUDFLARE_WORKERS_FREE_ONLY=True,
        CLOUDFLARE_IMAGE_DAILY_NEURON_LIMIT=9000,
    )
    @patch("ai_providers.image_services._record_image_usage")
    @patch("ai_providers.image_services._validate_image", return_value=b"normalized-image")
    @patch("ai_providers.image_services.requests.post")
    def test_cloudflare_flux_uses_verified_request_and_records_quota(
        self, post, validate, record
    ):
        class StreamResponse:
            headers = {}
            def __init__(self, body):
                self.body = body
                self.closed = False
            def iter_content(self, chunk_size):
                yield self.body
            def raise_for_status(self):
                pass
            def close(self):
                self.closed = True

        response = StreamResponse(json.dumps({
            "result": {"image": base64.b64encode(b"image-data").decode("ascii")}
        }).encode("utf-8"))
        post.return_value = response

        result = CloudflareImageProvider().generate_image("A careful product photograph")

        self.assertEqual(result, b"normalized-image")
        self.assertEqual(post.call_args.kwargs["json"], {
            "prompt": "A careful product photograph",
            "steps": 8,
        })
        self.provider_settings.refresh_from_db()
        self.assertEqual(self.provider_settings.cloudflare_neurons_used, Decimal("96.00"))
        record.assert_called_once()
        self.assertEqual(record.call_args.kwargs["quota_units"], Decimal("96.00"))

    @override_settings(
        CLOUDFLARE_ACCOUNT_ID="account",
        CLOUDFLARE_API_TOKEN="token",
        CLOUDFLARE_WORKERS_FREE_ONLY=True,
        CLOUDFLARE_IMAGE_DAILY_NEURON_LIMIT=50,
    )
    @patch("ai_providers.image_services.requests.post")
    def test_cloudflare_daily_quota_guard_blocks_generation(self, post):
        with self.assertRaises(RuntimeError):
            CloudflareImageProvider().generate_image("A test image")
        post.assert_not_called()

    @override_settings(
        CLOUDFLARE_ACCOUNT_ID="account",
        CLOUDFLARE_API_TOKEN="token",
        CLOUDFLARE_WORKERS_FREE_ONLY=False,
    )
    @patch("ai_providers.image_services.requests.post")
    def test_cloudflare_requires_explicit_free_plan_confirmation(self, post):
        with self.assertRaises(ValueError):
            CloudflareImageProvider().generate_image("A test image")
        post.assert_not_called()

    @override_settings(POLLINATIONS_CLASSIC_FREE_ENABLED=True)
    @patch("ai_providers.image_services._record_image_usage")
    @patch("ai_providers.image_services._validate_image", return_value=b"normalized-image")
    @patch("ai_providers.image_services.requests.get")
    def test_pollinations_uses_classic_endpoint_without_api_key(
        self, get, validate, record
    ):
        get.return_value = Mock(content=b"image-data")
        result = PollinationsImageProvider().generate_image("A natural lifestyle photograph")
        self.assertEqual(result, b"normalized-image")
        self.assertIn("image.pollinations.ai/prompt/", get.call_args.args[0])
        self.assertNotIn("Authorization", get.call_args.kwargs["headers"])
        self.assertEqual(get.call_args.kwargs["params"], {"width": 614, "height": 768})
        record.assert_called_once_with("pollinations", "sana", "carousel_visuals", None)


    @override_settings(POLLINATIONS_CLASSIC_FREE_ENABLED=True)
    @patch("ai_providers.image_services._record_image_usage")
    @patch("ai_providers.image_services._validate_image", return_value=b"normalized-image")
    @patch("ai_providers.image_services.requests.get")
    def test_pollinations_enforces_shared_45_second_cooldown(
        self, get, validate, record
    ):
        get.return_value = Mock(content=b"image-data")
        provider = PollinationsImageProvider()
        provider.generate_image("First image")
        with self.assertRaises(RuntimeError):
            provider.generate_image("Second image")
        self.assertEqual(get.call_count, 1)

    @override_settings(POLLINATIONS_CLASSIC_FREE_ENABLED=False)
    @patch("ai_providers.image_services.requests.get")
    def test_pollinations_disabled_endpoint_is_not_called(self, get):
        with self.assertRaises(ValueError):
            PollinationsImageProvider().generate_image("A test image")
        get.assert_not_called()

    @patch("ai_providers.image_services._record_image_usage")
    @patch("ai_providers.image_services._validate_image", return_value=b"normalized-image")
    @patch("ai_providers.image_services.requests.get")
    @patch("ai_providers.image_services.requests.post")
    def test_stable_horde_waits_for_result_and_downloads_image(
        self, post, get, validate, record
    ):
        submitted = Mock()
        submitted.json.return_value = {"id": "job-123"}
        post.return_value = submitted
        check = Mock()
        check.json.return_value = {"done": True, "faulted": False}
        status = Mock()
        status.json.return_value = {
            "generations": [{"img": "https://stablehorde.net/result.png", "model": "horde-test-model"}]
        }
        image = Mock(content=b"image-data", is_redirect=False)
        get.side_effect = [check, status, image]

        result = StableHordeImageProvider().generate_image("A test image")

        self.assertEqual(result, b"normalized-image")
        self.assertEqual(get.call_count, 3)
        record.assert_called_once_with(
            "stable_horde", "horde-test-model", "carousel_visuals", None
        )



class AutomaticFreeImageProviderTests(TestCase):
    @patch("ai_providers.factory.get_image_model_name", side_effect=lambda name: f"{name}-model")
    @patch("ai_providers.factory.get_automatic_free_image_providers", return_value={
        "cloudflare": "Cloudflare", "pollinations": "Pollinations",
    })
    @patch("ai_providers.factory.IMAGE_PROVIDERS", new_callable=dict)
    def test_tries_next_free_provider_after_failure(
        self, provider_classes, available, model_name
    ):
        cloudflare = Mock()
        cloudflare.return_value.generate_image.side_effect = RuntimeError("quota exhausted")
        pollinations = Mock()
        pollinations.return_value.generate_image.return_value = b"image-bytes"
        horde = Mock()
        provider_classes.update({
            "cloudflare": cloudflare,
            "pollinations": pollinations,
            "stable_horde": horde,
        })

        provider = AutoFreeImageProvider()
        result = provider.generate_image("A product photograph", usage_context={"user_id": 7})

        self.assertEqual(result, b"image-bytes")
        self.assertEqual(provider.last_provider_name, "pollinations")
        self.assertEqual(provider.last_model_name, "pollinations-model")
        cloudflare.return_value.generate_image.assert_called_once()
        pollinations.return_value.generate_image.assert_called_once_with(
            "A product photograph",
            model="pollinations-model",
            usage_context={"user_id": 7},
        )
        horde.assert_not_called()

    @patch("ai_providers.factory.get_automatic_free_image_providers", return_value={})
    def test_automatic_free_mode_never_selects_paid_providers(self, available):
        provider = AutoFreeImageProvider()
        with self.assertRaises(RuntimeError):
            provider.generate_image("A test image")



class ImageProviderQualityGateTests(TestCase):
    @override_settings(
        CLOUDFLARE_ACCOUNT_ID="account",
        CLOUDFLARE_API_TOKEN="token",
        CLOUDFLARE_WORKERS_FREE_ONLY=True,
        POLLINATIONS_CLASSIC_FREE_ENABLED=True,
    )
    def test_hosted_providers_stay_hidden_until_quality_is_approved(self):
        settings = AIProviderSettings.objects.create(
            cloudflare_image_enabled=True,
            pollinations_image_enabled=True,
            stable_horde_image_enabled=True,
        )
        available = get_available_image_providers()
        self.assertNotIn("cloudflare", available)
        self.assertNotIn("pollinations", available)
        self.assertNotIn("stable_horde", available)

        settings.cloudflare_image_quality_approved = True
        settings.pollinations_image_quality_approved = True
        settings.stable_horde_image_quality_approved = True
        settings.save()

        available = get_available_image_providers()
        self.assertIn("cloudflare", available)
        self.assertIn("pollinations", available)
        self.assertIn("stable_horde", available)


    @override_settings(STABLE_HORDE_AUTO_FALLBACK_ENABLED=False)
    @patch("ai_providers.factory.get_automatic_free_image_providers", return_value={})
    def test_horde_is_not_automatic_fallback_without_privacy_opt_in(self, available):
        with self.assertRaises(RuntimeError):
            AutoFreeImageProvider().generate_image("A private brand campaign concept")


class BoundedImageResponseTests(TestCase):
    class Response:
        headers = {}
        def __init__(self, chunks, headers=None):
            self.chunks = chunks
            self.headers = headers or {}
            self.closed = False
        def iter_content(self, chunk_size):
            yield from self.chunks
        def close(self):
            self.closed = True

    def test_reads_response_in_chunks_and_closes_it(self):
        response = self.Response([b"abc", b"def"])
        self.assertEqual(_read_bounded_response(response, max_bytes=6), b"abcdef")
        self.assertTrue(response.closed)

    def test_rejects_oversized_content_length_before_reading(self):
        response = self.Response([b"abc"], headers={"Content-Length": "11"})
        with self.assertRaisesRegex(ValueError, "oversized"):
            _read_bounded_response(response, max_bytes=10)
        self.assertTrue(response.closed)

    def test_rejects_stream_that_exceeds_limit_and_closes_it(self):
        response = self.Response([b"123456", b"78901"])
        with self.assertRaisesRegex(ValueError, "oversized"):
            _read_bounded_response(response, max_bytes=10)
        self.assertTrue(response.closed)
