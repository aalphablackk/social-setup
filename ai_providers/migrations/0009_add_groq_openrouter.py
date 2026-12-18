from django.db import migrations, models


PROVIDER_CHOICES = [
    ("gemini", "Google Gemini"),
    ("openai", "OpenAI"),
    ("groq", "Groq"),
    ("openrouter", "OpenRouter"),
]


class Migration(migrations.Migration):
    dependencies = [
        ("ai_providers", "0008_pollinations_rate_limit_state"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiprovidersettings",
            name="groq_enabled",
            field=models.BooleanField(default=False, help_text="Allow users to select Groq."),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="openrouter_enabled",
            field=models.BooleanField(default=False, help_text="Allow users to select OpenRouter."),
        ),
        migrations.AlterField(
            model_name="aiprovidersettings",
            name="default_provider",
            field=models.CharField(choices=PROVIDER_CHOICES, default="gemini", max_length=20),
        ),
        migrations.AlterField(
            model_name="aiproviderpreference",
            name="default_provider",
            field=models.CharField(choices=PROVIDER_CHOICES, default="gemini", max_length=20),
        ),
        migrations.AlterField(
            model_name="aiusagerecord",
            name="provider",
            field=models.CharField(
                choices=PROVIDER_CHOICES + [
                    ("cloudflare", "Cloudflare Workers AI"),
                    ("pollinations", "Pollinations"),
                    ("stable_horde", "Stable Horde"),
                ],
                max_length=20,
            ),
        ),
    ]
