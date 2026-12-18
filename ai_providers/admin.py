from django.contrib import admin

from ai_providers.models import AIProviderPreference, AIProviderSettings, AIUsageRecord


@admin.register(AIProviderSettings)
class AIProviderSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "default_provider", "gemini_enabled", "openai_enabled", "groq_enabled",
        "openrouter_enabled", "freellmapi_enabled", "ollama_enabled",
        "default_image_provider", "cloudflare_image_enabled",
        "pollinations_image_enabled", "stable_horde_image_enabled",
        "cloudflare_image_quality_approved", "pollinations_image_quality_approved",
        "stable_horde_image_quality_approved", "cloudflare_neurons_used",
        "cloudflare_usage_date", "pollinations_last_request_at",
    )
    fieldsets = (
        ("Text generation", {
            "fields": (
                "default_provider",
                ("gemini_enabled", "openai_enabled"),
                ("groq_enabled", "openrouter_enabled"),
                ("freellmapi_enabled", "ollama_enabled"),
            ),
            "description": (
                "Enable only providers whose credentials, model configuration, "
                "account terms and cost exposure have been reviewed. Automatic "
                "free-first routing never includes paid OpenAI."
            ),
        }),
        ("Image generation", {
            "fields": (
                "default_image_provider",
                ("cloudflare_image_enabled", "cloudflare_image_quality_approved"),
                ("pollinations_image_enabled", "pollinations_image_quality_approved"),
                ("stable_horde_image_enabled", "stable_horde_image_quality_approved"),
            ),
            "description": (
                "A provider must be enabled and separately quality-approved "
                "before it is exposed. Verify account billing and privacy before "
                "enabling hosted services."
            ),
        }),
        ("Usage and quota telemetry", {
            "fields": (
                "cloudflare_usage_date",
                "cloudflare_neurons_used",
                "pollinations_last_request_at",
            ),
            "description": (
                "Read-only application-side usage counters; these do not prove "
                "provider billing status."
            ),
        }),
    )
    readonly_fields = (
        "cloudflare_usage_date",
        "cloudflare_neurons_used",
        "pollinations_last_request_at",
    )

    def has_add_permission(self, request):
        return not AIProviderSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AIUsageRecord)
class AIUsageRecordAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "provider", "model_name", "usage_kind", "task_type",
        "user_id_snapshot", "brand_id_snapshot", "research_run",
        "input_tokens", "cached_input_tokens", "output_tokens", "total_tokens",
        "estimated_cost_usd", "quota_units", "image_count",
    )
    list_filter = ("provider", "usage_kind", "task_type", "model_name", "created_at")
    search_fields = (
        "model_name", "task_type", "user_id_snapshot", "brand_id_snapshot",
        "content_draft_id_snapshot", "content_generation_job_id_snapshot",
        "carousel_visual_job_id_snapshot",
    )
    readonly_fields = tuple(field.name for field in AIUsageRecord._meta.fields)
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_view_permission(self, request, obj=None):
        # Audit records should be inspectable by staff without becoming editable.
        return bool(request.user and request.user.is_staff)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AIProviderPreference)
class AIProviderPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "default_provider", "default_image_provider", "updated_at")
    search_fields = ("user__username", "user__email")
    list_filter = ("default_provider", "default_image_provider")
    readonly_fields = ("updated_at",)
