from django.contrib import admin
from django.test import TestCase

from ai_providers.admin import (
    AIProviderPreferenceAdmin,
    AIProviderSettingsAdmin,
    AIUsageRecordAdmin,
)
from ai_providers.models import AIProviderPreference, AIProviderSettings, AIUsageRecord
from research.admin import ResearchRunAdmin
from research.models import ResearchRun


class AIProviderAdminConfigurationTests(TestCase):
    def setUp(self):
        self.request = type(
            "AdminRequest", (), {
                "user": type("AdminUser", (), {"is_superuser": True, "is_staff": True})()
            }
        )()

    def test_usage_records_are_viewable_but_immutable_in_admin(self):
        model_admin = AIUsageRecordAdmin(AIUsageRecord, admin.site)
        self.assertTrue(model_admin.has_view_permission(self.request))
        self.assertFalse(model_admin.has_add_permission(self.request))
        self.assertFalse(model_admin.has_change_permission(self.request))
        self.assertFalse(model_admin.has_delete_permission(self.request))
        self.assertEqual(
            set(model_admin.readonly_fields),
            {field.name for field in AIUsageRecord._meta.fields},
        )

    def test_usage_admin_exposes_operation_and_audit_filters(self):
        model_admin = AIUsageRecordAdmin(AIUsageRecord, admin.site)
        self.assertIn("usage_kind", model_admin.list_display)
        self.assertIn("usage_kind", model_admin.list_filter)
        self.assertIn("user_id_snapshot", model_admin.search_fields)
        self.assertIn("brand_id_snapshot", model_admin.search_fields)

    def test_provider_settings_are_grouped_for_safe_configuration(self):
        model_admin = AIProviderSettingsAdmin(AIProviderSettings, admin.site)
        fieldset_names = [name for name, _options in model_admin.fieldsets]
        self.assertEqual(
            fieldset_names,
            ["Text generation", "Image generation", "Usage and quota telemetry"],
        )
        self.assertIn("cloudflare_neurons_used", model_admin.readonly_fields)

    def test_provider_settings_admin_exposes_every_supported_provider_control(self):
        model_admin = AIProviderSettingsAdmin(AIProviderSettings, admin.site)
        fieldsets = dict(model_admin.fieldsets)
        text_fields = {
            field
            for row in fieldsets["Text generation"]["fields"]
            for field in (row if isinstance(row, (tuple, list)) else (row,))
        }
        image_fields = {
            field
            for row in fieldsets["Image generation"]["fields"]
            for field in (row if isinstance(row, (tuple, list)) else (row,))
        }

        self.assertTrue({
            "gemini_enabled",
            "openai_enabled",
            "groq_enabled",
            "openrouter_enabled",
            "freellmapi_enabled",
            "ollama_enabled",
        }.issubset(text_fields))
        self.assertTrue({
            "cloudflare_image_enabled",
            "cloudflare_image_quality_approved",
            "pollinations_image_enabled",
            "pollinations_image_quality_approved",
            "stable_horde_image_enabled",
            "stable_horde_image_quality_approved",
        }.issubset(image_fields))

    def test_provider_preference_admin_supports_provider_filtering(self):
        model_admin = AIProviderPreferenceAdmin(AIProviderPreference, admin.site)
        self.assertIn("default_provider", model_admin.list_filter)
        self.assertIn("default_image_provider", model_admin.list_filter)


class ResearchRunAdminMonitoringTests(TestCase):
    def test_research_run_admin_exposes_collector_and_execution_health(self):
        model_admin = ResearchRunAdmin(ResearchRun, admin.site)
        for field in (
            "stage", "status", "search_count", "tavily_request_count",
            "result_count", "last_activity_at",
        ):
            self.assertIn(field, model_admin.list_display)
        self.assertIn("collection_status", model_admin.readonly_fields)
        self.assertIn("error_message", model_admin.readonly_fields)
