from django.contrib import admin

from ai_providers.models import AIProviderPreference, AIProviderSettings, AIUsageRecord


@admin.register(AIProviderSettings)
class AIProviderSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "default_provider", "gemini_enabled", "openai_enabled", "groq_enabled", "openrouter_enabled",
        "default_image_provider", "cloudflare_image_enabled",
        "pollinations_image_enabled", "stable_horde_image_enabled",
        "cloudflare_image_quality_approved", "pollinations_image_quality_approved",
        "stable_horde_image_quality_approved", "cloudflare_neurons_used",
        "cloudflare_usage_date", "pollinations_last_request_at",
    )
    readonly_fields = (
        "cloudflare_usage_date", "cloudflare_neurons_used",
        "pollinations_last_request_at",
    )
    fieldsets = (
        ("Text generation providers", {
            "description": (
                "Enable the text providers users may select. The default must be enabled."
            ),
            "fields": ("gemini_enabled", "openai_enabled", "groq_enabled", "openrouter_enabled", "default_provider"),
        }),
        ("Image generation providers", {
            "description": (
                "Image providers are configured independently. Availability also depends "
                "on credentials, runtime configuration and quality approval."
            ),
            "fields": (
                "default_image_provider", "cloudflare_image_enabled",
                "pollinations_image_enabled", "stable_horde_image_enabled",
            ),
        }),
        ("Image quality approvals", {
            "description": (
                "Keep approvals disabled until representative quality benchmarks pass."
            ),
            "fields": (
                "cloudflare_image_quality_approved",
                "pollinations_image_quality_approved",
                "stable_horde_image_quality_approved",
            ),
        }),
        ("Provider usage and quota telemetry", {
            "description": "Read-only operational telemetry maintained by provider services.",
            "fields": (
                "cloudflare_usage_date", "cloudflare_neurons_used",
                "pollinations_last_request_at",
            ),
        }),
    )

    def has_add_permission(self, request):
        return not AIProviderSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AIUsageRecord)
class AIUsageRecordAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "provider", "model_name", "task_type", "research_run",
        "input_tokens", "cached_input_tokens", "output_tokens", "total_tokens",
        "estimated_cost_usd", "quota_units", "image_count",
    )
    list_filter = ("provider", "task_type", "model_name", "created_at")
    search_fields = ("model_name", "task_type")
    readonly_fields = (
        "provider", "model_name", "task_type", "research_run", "input_tokens",
        "cached_input_tokens", "output_tokens", "total_tokens", "estimated_cost_usd",
        "quota_units", "image_count", "created_at",
    )


@admin.register(AIProviderPreference)
class AIProviderPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "default_provider", "default_image_provider", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("updated_at",)
