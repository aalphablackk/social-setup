from django.contrib import admin
from django.test import RequestFactory, SimpleTestCase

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
            "gemini_enabled", "openai_enabled", "default_provider",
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
