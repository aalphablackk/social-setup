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

    provider = models.CharField(max_length=20, choices=Provider.choices)
    model_name = models.CharField(max_length=120)
    task_type = models.CharField(max_length=60, default="general")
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
