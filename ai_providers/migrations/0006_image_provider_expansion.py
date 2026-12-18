from django.db import migrations, models


def migrate_carousel_visual_overrides(apps, schema_editor):
    Preference = apps.get_model("ai_providers", "AIProviderPreference")
    ProviderSettings = apps.get_model("ai_providers", "AIProviderSettings")
    provider_settings = ProviderSettings.objects.first()
    fallback = "openai" if (
        provider_settings
        and not provider_settings.gemini_enabled
        and provider_settings.openai_enabled
    ) else "gemini"

    if (
        provider_settings
        and provider_settings.default_image_provider == "gemini"
        and not provider_settings.gemini_enabled
    ):
        provider_settings.default_image_provider = fallback
        provider_settings.save(update_fields=["default_image_provider"])

    for preference in Preference.objects.all().iterator():
        text_overrides = dict(preference.operation_overrides or {})
        image_provider = text_overrides.pop("carousel_visuals", None)
        if image_provider:
            if image_provider == "gemini" and provider_settings and not provider_settings.gemini_enabled:
                image_provider = fallback
            if image_provider == "openai" and provider_settings and not provider_settings.openai_enabled:
                image_provider = fallback
            image_overrides = dict(preference.image_operation_overrides or {})
            image_overrides["carousel_visuals"] = image_provider
            preference.image_operation_overrides = image_overrides
            preference.operation_overrides = text_overrides
        if (
            preference.default_image_provider == "gemini"
            and provider_settings
            and not provider_settings.gemini_enabled
        ):
            preference.default_image_provider = fallback
        preference.save(update_fields=[
            "default_image_provider", "image_operation_overrides", "operation_overrides"
        ])



def reverse_migrate_carousel_visual_overrides(apps, schema_editor):
    Preference = apps.get_model("ai_providers", "AIProviderPreference")
    for preference in Preference.objects.all().iterator():
        image_overrides = dict(preference.image_operation_overrides or {})
        image_provider = image_overrides.pop("carousel_visuals", None)
        if image_provider:
            text_overrides = dict(preference.operation_overrides or {})
            text_overrides["carousel_visuals"] = image_provider
            preference.operation_overrides = text_overrides
            preference.image_operation_overrides = image_overrides
            preference.save(update_fields=[
                "image_operation_overrides", "operation_overrides"
            ])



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
                default="gemini",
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
        migrations.RunPython(
            migrate_carousel_visual_overrides,
            reverse_migrate_carousel_visual_overrides,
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
