from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

# Create your models here.

class AIProviderSettings(models.Model):
    class Provider(models.TextChoices):
        GEMINI = "gemini", "Google Gemini"
        OPENAI = "openai", "OpenAI"

    gemini_enabled = models.BooleanField(
        default=True,
        help_text="Allow users to select Google Gemini.",
    )
    openai_enabled = models.BooleanField(
        default=False,
        help_text="Allow users to select OpenAI.",
    )
    default_provider = models.CharField(
        max_length=20,
        choices=Provider.choices,
        default=Provider.GEMINI,
    )

    class Meta:
        verbose_name = "AI provider settings"
        verbose_name_plural = "AI provider settings"

    def clean(self):
        super().clean()

        if not self.gemini_enabled and not self.openai_enabled:
            raise ValidationError(
                "At least one AI provider must be enabled."
            )

        if (
            self.default_provider == self.Provider.GEMINI
            and not self.gemini_enabled
        ):
            raise ValidationError(
                "Gemini must be enabled to use it as the default."
            )

        if (
            self.default_provider == self.Provider.OPENAI
            and not self.openai_enabled
        ):
            raise ValidationError(
                "OpenAI must be enabled to use it as the default."
            )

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

    class UsageKind(models.TextChoices):
        TEXT = "text", "Text generation"
        IMAGE = "image", "Image generation"

    provider = models.CharField(max_length=20, choices=Provider.choices)
    model_name = models.CharField(max_length=120)
    task_type = models.CharField(max_length=60, default="general")
    usage_kind = models.CharField(max_length=12, choices=UsageKind.choices, default=UsageKind.TEXT)
    image_count = models.PositiveSmallIntegerField(null=True, blank=True)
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
                "operation_overrides": "Choose Gemini or OpenAI for every override."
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
