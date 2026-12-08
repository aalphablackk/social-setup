from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("ai_providers", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AIProviderPreference",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("default_provider", models.CharField(
                    choices=[("gemini", "Google Gemini"), ("openai", "OpenAI")],
                    default="gemini",
                    max_length=20,
                )),
                ("operation_overrides", models.JSONField(
                    blank=True,
                    default=dict,
                    help_text="Optional provider overrides keyed by AI operation.",
                )),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="ai_provider_preference",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "verbose_name": "AI provider preference",
                "verbose_name_plural": "AI provider preferences",
            },
        ),
    ]
