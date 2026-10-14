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
