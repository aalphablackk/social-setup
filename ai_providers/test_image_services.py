import base64
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from ai_providers.factory import get_ai_image_provider, get_image_model_name
from ai_providers.models import AIProviderSettings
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
        )
        with self.assertRaises(ValueError):
            get_ai_image_provider(
                provider_name="gemini",
                user=self.user,
                operation="carousel_visuals",
            )
        self.assertFalse(settings.gemini_enabled)
