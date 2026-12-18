from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

# Create your models here.

class AIProviderSettings(models.Model):
    class Provider(models.TextChoices):
        AUTO_FREE = "auto_free", "Automatic (free providers only)"
        AUTO_FREE = "auto_free", "Automatic (free providers only)"
        GEMINI = "gemini", "Google Gemini"
        OPENAI = "openai", "OpenAI"
        GROQ = "groq", "Groq"
        OPENROUTER = "openrouter", "OpenRouter"
        FREELLMAPI = "freellmapi", "FreeLLMAPI"
        OLLAMA = "ollama", "Ollama (local endpoint)"
        GROQ = "groq", "Groq"
        OPENROUTER = "openrouter", "OpenRouter"
        FREELLMAPI = "freellmapi", "FreeLLMAPI"
        OLLAMA = "ollama", "Ollama (local endpoint)"

    class ImageProvider(models.TextChoices):
        AUTO_FREE = "auto_free", "Automatic (free providers only)"
        GEMINI = "gemini", "Google Gemini"
        OPENAI = "openai", "OpenAI"
        GROQ = "groq", "Groq"
        OPENROUTER = "openrouter", "OpenRouter"
        FREELLMAPI = "freellmapi", "FreeLLMAPI"
        OLLAMA = "ollama", "Ollama"
        CLOUDFLARE = "cloudflare", "Cloudflare Workers AI"
        POLLINATIONS = "pollinations", "Pollinations (classic free API)"
        STABLE_HORDE = "stable_horde", "Stable Horde"

    gemini_enabled = models.BooleanField(
        default=True,
        help_text="Allow users to select Google Gemini.",
    )
    openai_enabled = models.BooleanField(
        default=False,
        help_text="Allow users to select OpenAI.",
    )
    groq_enabled = models.BooleanField(default=False)
    openrouter_enabled = models.BooleanField(default=False)
    freellmapi_enabled = models.BooleanField(default=False)
    ollama_enabled = models.BooleanField(default=False)
    groq_enabled = models.BooleanField(default=False)
    openrouter_enabled = models.BooleanField(default=False)
    freellmapi_enabled = models.BooleanField(default=False)
    ollama_enabled = models.BooleanField(default=False)
    default_provider = models.CharField(
        max_length=20,
        choices=Provider.choices,
        default=Provider.GEMINI,
    )
    cloudflare_image_enabled = models.BooleanField(default=False)
    pollinations_image_enabled = models.BooleanField(default=False)
    stable_horde_image_enabled = models.BooleanField(default=False)
    cloudflare_image_quality_approved = models.BooleanField(
        default=False,
        help_text="Expose Cloudflare only after representative image-quality benchmarks pass.",
    )
    pollinations_image_quality_approved = models.BooleanField(
        default=False,
        help_text="Expose Pollinations only after representative image-quality benchmarks pass.",
    )
    stable_horde_image_quality_approved = models.BooleanField(
        default=False,
        help_text="Expose Stable Horde only after representative image-quality benchmarks pass.",
    )
    default_image_provider = models.CharField(
        max_length=20,
        choices=ImageProvider.choices,
        default=ImageProvider.GEMINI,
    )
    cloudflare_usage_date = models.DateField(null=True, blank=True)
    cloudflare_neurons_used = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pollinations_last_request_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "AI provider settings"
        verbose_name_plural = "AI provider settings"

    def clean(self):
        super().clean()

        if not any((self.gemini_enabled, self.openai_enabled, self.groq_enabled, self.openrouter_enabled, self.freellmapi_enabled, self.ollama_enabled)):
            raise ValidationError(
                "At least one text AI provider must be enabled."
            )
        image_enabled = {
            self.ImageProvider.AUTO_FREE: True,
            self.ImageProvider.GEMINI: self.gemini_enabled,
            self.ImageProvider.OPENAI: self.openai_enabled,
            self.ImageProvider.CLOUDFLARE: (
                self.cloudflare_image_enabled and self.cloudflare_image_quality_approved
            ),
            self.ImageProvider.POLLINATIONS: (
                self.pollinations_image_enabled and self.pollinations_image_quality_approved
            ),
            self.ImageProvider.STABLE_HORDE: (
                self.stable_horde_image_enabled and self.stable_horde_image_quality_approved
            ),
        }
        if not image_enabled.get(self.default_image_provider, False):
            raise ValidationError({
                "default_image_provider": "Enable the selected image provider before making it the default."
            })

        if (
            self.default_provider == self.Provider.GEMINI
            and not self.gemini_enabled
        ):
            raise ValidationError(
                "Gemini must be enabled to use it as the default."
            )

        enabled_text = {
            "gemini": self.gemini_enabled, "openai": self.openai_enabled,
            "groq": self.groq_enabled, "openrouter": self.openrouter_enabled,
            "freellmapi": self.freellmapi_enabled, "ollama": self.ollama_enabled,
            "auto_free": True,
        }
        if not enabled_text.get(self.default_provider, False):
            raise ValidationError("Enable the selected text provider before making it the default.")

    def save(self, *args, **kwargs):
        self.full_clean()
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Default AI provider: {self.get_default_provider_display()}"


class AIUsageRecord(models.Model):
    """Token usage recorded for each successful AI provider request."""

    class Provider(models.TextChoices):
        GEMINI = "gemini", "Google Gemini"
        OPENAI = "openai", "OpenAI"
        GROQ = "groq", "Groq"
        OPENROUTER = "openrouter", "OpenRouter"
        FREELLMAPI = "freellmapi", "FreeLLMAPI"
        OLLAMA = "ollama", "Ollama"
        CLOUDFLARE = "cloudflare", "Cloudflare Workers AI"
        POLLINATIONS = "pollinations", "Pollinations"
        STABLE_HORDE = "stable_horde", "Stable Horde"

    class UsageKind(models.TextChoices):
        TEXT = "text", "Text generation"
        IMAGE = "image", "Image generation"

    provider = models.CharField(max_length=20, choices=Provider.choices)
    model_name = models.CharField(max_length=120)
    task_type = models.CharField(max_length=60, default="general")
    usage_kind = models.CharField(max_length=12, choices=UsageKind.choices, default=UsageKind.TEXT)
    image_count = models.PositiveSmallIntegerField(null=True, blank=True)
    quota_units = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    user_id_snapshot = models.CharField(max_length=64, blank=True)
    brand_id_snapshot = models.CharField(max_length=64, blank=True)
    content_draft_id_snapshot = models.CharField(max_length=64, blank=True)
    content_generation_job_id_snapshot = models.CharField(max_length=64, blank=True)
    carousel_visual_job_id_snapshot = models.CharField(max_length=64, blank=True)
    research_run = models.ForeignKey(
        "research.ResearchRun",
        on_delete=models.SET_NULL,
        related_name="ai_usage_records",
        null=True,
        blank=True,
    )
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    cached_input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    total_tokens = models.PositiveIntegerField(null=True, blank=True)
    estimated_cost_usd = models.DecimalField(
        max_digits=14,
        decimal_places=8,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "AI usage record"
        verbose_name_plural = "AI usage records"

    def __str__(self):
        return f"{self.provider} / {self.model_name} / {self.task_type}"



class AIProviderPreference(models.Model):
    """Per-user provider defaults and optional operation-specific overrides."""

    class Operation(models.TextChoices):
        IDEAS = "ideas", "Idea discovery"
        CAROUSEL = "carousel", "Carousel copy"
        CAPTION = "caption", "Caption"
        HASHTAGS = "hashtags", "Hashtag suggestions"
        TALKING_HEAD = "talking_head", "Talking-head script"
        AI_EDITING = "ai_editing", "AI-assisted editing"
        CAROUSEL_VISUALS = "carousel_visuals", "Carousel visuals"
        CONTENT_PACKAGE = "content_package", "Full content package"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_provider_preference",
    )
    default_provider = models.CharField(
        max_length=20,
        choices=AIProviderSettings.Provider.choices,
        default=AIProviderSettings.Provider.GEMINI,
    )
    default_image_provider = models.CharField(
        max_length=20,
        choices=AIProviderSettings.ImageProvider.choices,
        default=AIProviderSettings.ImageProvider.GEMINI,
    )
    image_operation_overrides = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional image-provider overrides keyed by image operation.",
    )
    operation_overrides = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional provider overrides keyed by AI operation.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI provider preference"
        verbose_name_plural = "AI provider preferences"

    def clean(self):
        super().clean()
        allowed_operations = {value for value, _label in self.Operation.choices}
        allowed_providers = {value for value, _label in AIProviderSettings.Provider.choices}
        if not isinstance(self.operation_overrides, dict):
            raise ValidationError({"operation_overrides": "Provider overrides must be an object."})
        invalid_operations = set(self.operation_overrides) - allowed_operations
        if invalid_operations:
            raise ValidationError({
                "operation_overrides": "One or more operation names are not supported."
            })
        invalid_providers = set(self.operation_overrides.values()) - allowed_providers
        if invalid_providers:
            raise ValidationError({
                "operation_overrides": "Choose a text provider for every text override."
            })
        if not isinstance(self.image_operation_overrides, dict):
            raise ValidationError({"image_operation_overrides": "Image overrides must be an object."})
        allowed_image_providers = {
            value for value, _label in AIProviderSettings.ImageProvider.choices
        }
        if set(self.image_operation_overrides.values()) - allowed_image_providers:
            raise ValidationError({
                "image_operation_overrides": "Choose a supported image provider for every image override."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def provider_for(self, operation=None):
        if operation:
            return self.operation_overrides.get(operation, self.default_provider)
        return self.default_provider

    def __str__(self):
        return f"{self.user} — {self.default_provider}"
