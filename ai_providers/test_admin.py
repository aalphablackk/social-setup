from django.contrib import admin
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse

from ai_providers.admin import AIProviderSettingsAdmin
from ai_providers.models import AIProviderSettings


class AIProviderSettingsAdminTests(SimpleTestCase):
    def setUp(self):
        self.model_admin = AIProviderSettingsAdmin(AIProviderSettings, admin.site)
        self.request = RequestFactory().get("/admin/")

    def test_change_form_exposes_every_supported_setting_field(self):
        form_class = self.model_admin.get_form(self.request)
        form_fields = set(form_class.base_fields)
        readonly_fields = set(self.model_admin.get_readonly_fields(self.request))
        configured_fields = {
            field
            for _title, options in self.model_admin.get_fieldsets(self.request)
            for field in options["fields"]
        }
        expected_fields = {
            "gemini_enabled", "openai_enabled", "groq_enabled", "openrouter_enabled", "default_provider",
            "default_image_provider", "cloudflare_image_enabled",
            "pollinations_image_enabled", "stable_horde_image_enabled",
            "cloudflare_image_quality_approved",
            "pollinations_image_quality_approved",
            "stable_horde_image_quality_approved", "cloudflare_usage_date",
            "cloudflare_neurons_used", "pollinations_last_request_at",
        }

        self.assertEqual(configured_fields, expected_fields)
        self.assertEqual(form_fields | readonly_fields, expected_fields)

    def test_provider_settings_are_grouped_by_generation_modality(self):
        self.assertEqual(
            [title for title, _options in self.model_admin.get_fieldsets(self.request)],
            [
                "Text generation providers",
                "Image generation providers",
                "Image quality approvals",
                "Provider usage and quota telemetry",
            ],
        )

    def test_operational_telemetry_remains_read_only(self):
        self.assertEqual(
            set(self.model_admin.get_readonly_fields(self.request)),
            {
                "cloudflare_usage_date",
                "cloudflare_neurons_used",
                "pollinations_last_request_at",
            },
        )


class AIProviderSettingsAdminPageTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        user_model = get_user_model()
        self.admin_user = user_model.objects.create_superuser(
            username="provider-admin-test",
            email="provider-admin-test@example.com",
            password="test-only-password",
        )
        self.client.force_login(self.admin_user)
        self.settings = AIProviderSettings.objects.create()

    def test_rendered_change_page_contains_all_provider_configuration_fields(self):
        url = reverse(
            "admin:ai_providers_aiprovidersettings_change",
            args=(self.settings.pk,),
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        for field_name in (
            "gemini_enabled",
            "openai_enabled",
            "groq_enabled",
            "openrouter_enabled",
            "default_provider",
            "default_image_provider",
            "cloudflare_image_enabled",
            "pollinations_image_enabled",
            "stable_horde_image_enabled",
            "cloudflare_image_quality_approved",
            "pollinations_image_quality_approved",
            "stable_horde_image_quality_approved",
            "cloudflare_usage_date",
            "cloudflare_neurons_used",
            "pollinations_last_request_at",
        ):
            with self.subTest(field=field_name):
                self.assertContains(response, f'name="{field_name}"' if field_name not in {
                    "cloudflare_usage_date",
                    "cloudflare_neurons_used",
                    "pollinations_last_request_at",
                } else field_name)

        self.assertContains(response, "Text generation providers")
        self.assertContains(response, "Image generation providers")
        self.assertContains(response, "Image quality approvals")
        self.assertContains(response, "Provider usage and quota telemetry")
