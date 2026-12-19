from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai_providers.factory import (
    get_ai_provider,
    get_user_provider_preference,
    resolve_ai_provider_name,
)
from ai_providers.models import AIProviderPreference, AIProviderSettings


@override_settings(GEMINI_API_KEY="test-key", OPENAI_API_KEY="test-key", GROQ_API_KEY="test-groq", OPENROUTER_API_KEY="test-openrouter")
class AIProviderPreferenceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="provider-preference-user",
            password="test-password",
        )
        AIProviderSettings.objects.create(
            gemini_enabled=True,
            openai_enabled=True,
            default_provider=AIProviderSettings.Provider.GEMINI,
        )

    def test_new_user_inherits_site_default(self):
        preference = get_user_provider_preference(self.user)
        self.assertEqual(preference.default_provider, "gemini")
        self.assertEqual(resolve_ai_provider_name(user=self.user), "gemini")

    def test_user_default_overrides_site_default(self):
        preference = get_user_provider_preference(self.user)
        preference.default_provider = AIProviderSettings.Provider.OPENAI
        preference.save()
        self.assertEqual(resolve_ai_provider_name(user=self.user), "openai")

    def test_operation_override_takes_precedence_over_user_default(self):
        preference = get_user_provider_preference(self.user)
        preference.default_provider = AIProviderSettings.Provider.GEMINI
        preference.operation_overrides = {"caption": "openai"}
        preference.save()
        self.assertEqual(
            resolve_ai_provider_name(user=self.user, operation="caption"),
            "openai",
        )
        self.assertEqual(
            resolve_ai_provider_name(user=self.user, operation="carousel"),
            "gemini",
        )

    def test_explicit_request_choice_takes_precedence_over_saved_override(self):
        preference = get_user_provider_preference(self.user)
        preference.operation_overrides = {"caption": "openai"}
        preference.save()
        self.assertEqual(
            resolve_ai_provider_name(
                user=self.user,
                operation="caption",
                provider_name="gemini",
            ),
            "gemini",
        )

    def test_disabled_provider_is_rejected_without_silent_fallback(self):
        preference = get_user_provider_preference(self.user)
        preference.operation_overrides = {"caption": "openai"}
        preference.save()
        settings_obj = AIProviderSettings.objects.get(pk=1)
        settings_obj.openai_enabled = False
        settings_obj.save()
        with self.assertRaisesMessage(ValueError, "disabled or missing its server-side API key"):
            resolve_ai_provider_name(user=self.user, operation="caption")

    def test_invalid_operation_or_provider_override_is_rejected(self):
        preference = AIProviderPreference(
            user=self.user,
            operation_overrides={"not_an_operation": "gemini"},
        )
        with self.assertRaises(ValidationError):
            preference.full_clean()
        preference.operation_overrides = {"caption": "unknown-provider"}
        with self.assertRaises(ValidationError):
            preference.full_clean()

    def test_provider_factory_uses_resolved_user_choice(self):
        preference = get_user_provider_preference(self.user)
        preference.default_provider = "openai"
        preference.save()
        fake_provider = Mock()
        with patch("ai_providers.factory.PROVIDERS", {"openai": lambda: fake_provider}):
            self.assertIs(
                get_ai_provider(user=self.user, operation="caption"),
                fake_provider,
            )

    def test_groq_and_openrouter_can_be_selected_and_resolved(self):
        from ai_providers.factory import get_available_providers
        settings_obj = AIProviderSettings.objects.get(pk=1)
        settings_obj.groq_enabled = True
        settings_obj.openrouter_enabled = True
        settings_obj.save()
        self.assertIn("groq", get_available_providers())
        self.assertIn("openrouter", get_available_providers())
        preference = get_user_provider_preference(self.user)
        preference.default_provider = "groq"
        preference.operation_overrides = {"caption": "openrouter"}
        preference.save()
        self.assertEqual(resolve_ai_provider_name(user=self.user), "groq")
        self.assertEqual(resolve_ai_provider_name(user=self.user, operation="caption"), "openrouter")

    def test_anonymous_user_cannot_resolve_a_user_preference(self):
        anonymous = SimpleNamespace(is_authenticated=False)
        with self.assertRaisesMessage(ValueError, "Sign in"):
            get_user_provider_preference(anonymous)


@override_settings(GEMINI_API_KEY="test-key", OPENAI_API_KEY="test-key", GROQ_API_KEY="test-groq", OPENROUTER_API_KEY="test-openrouter")
class AIProviderSettingsViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="provider-settings-user",
            password="test-password",
        )
        AIProviderSettings.objects.create(
            gemini_enabled=True,
            openai_enabled=True,
            default_provider=AIProviderSettings.Provider.GEMINI,
        )

    def test_settings_page_requires_authentication(self):
        from django.urls import reverse

        response = self.client.get(reverse("ai_providers:settings"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_user_can_save_default_and_operation_override(self):
        from django.urls import reverse

        self.client.login(username="provider-settings-user", password="test-password")
        response = self.client.post(reverse("ai_providers:settings"), {
            "default_provider": "gemini",
            "provider_caption": "openai",
        })
        self.assertRedirects(response, reverse("ai_providers:settings"))
        preference = AIProviderPreference.objects.get(user=self.user)
        self.assertEqual(preference.default_provider, "gemini")
        self.assertEqual(preference.operation_overrides, {"caption": "openai"})

    def test_settings_page_explains_when_no_provider_is_configured(self):
        from django.urls import reverse

        with patch("ai_providers.forms.get_available_providers", return_value={}):
            self.client.login(username="provider-settings-user", password="test-password")
            response = self.client.get(reverse("ai_providers:settings"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No AI provider is currently enabled and configured")
