from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0005_usage_attribution_snapshots"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiprovidersettings",
            name="cloudflare_image_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="pollinations_image_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="stable_horde_image_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="default_image_provider",
            field=models.CharField(
                choices=[
                    ("auto_free", "Automatic (free providers only)"),
                    ("gemini", "Google Gemini"),
                    ("openai", "OpenAI"),
                    ("cloudflare", "Cloudflare Workers AI"),
                    ("pollinations", "Pollinations (classic free API)"),
                    ("stable_horde", "Stable Horde"),
                ],
                default="auto_free",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="cloudflare_usage_date",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="cloudflare_neurons_used",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="aiproviderpreference",
            name="default_image_provider",
            field=models.CharField(
                choices=[
                    ("auto_free", "Automatic (free providers only)"),
                    ("gemini", "Google Gemini"),
                    ("openai", "OpenAI"),
                    ("cloudflare", "Cloudflare Workers AI"),
                    ("pollinations", "Pollinations (classic free API)"),
                    ("stable_horde", "Stable Horde"),
                ],
                default="gemini",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="aiproviderpreference",
            name="image_operation_overrides",
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text="Optional image-provider overrides keyed by image operation.",
            ),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="quota_units",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
        migrations.AlterField(
            model_name="aiusagerecord",
            name="provider",
            field=models.CharField(
                choices=[
                    ("gemini", "Google Gemini"),
                    ("openai", "OpenAI"),
                    ("cloudflare", "Cloudflare Workers AI"),
                    ("pollinations", "Pollinations"),
                    ("stable_horde", "Stable Horde"),
                ],
                max_length=20,
            ),
        ),
    ]
