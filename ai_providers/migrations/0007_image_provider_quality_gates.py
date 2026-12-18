from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0006_image_provider_expansion"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiprovidersettings",
            name="cloudflare_image_quality_approved",
            field=models.BooleanField(
                default=False,
                help_text="Expose Cloudflare only after representative image-quality benchmarks pass.",
            ),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="pollinations_image_quality_approved",
            field=models.BooleanField(
                default=False,
                help_text="Expose Pollinations only after representative image-quality benchmarks pass.",
            ),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="stable_horde_image_quality_approved",
            field=models.BooleanField(
                default=False,
                help_text="Expose Stable Horde only after representative image-quality benchmarks pass.",
            ),
        ),
    ]
