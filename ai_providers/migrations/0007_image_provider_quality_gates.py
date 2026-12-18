from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0006_image_provider_expansion"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiprovidersettings",
            name="cloudflare_image_quality_approved",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="pollinations_image_quality_approved",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="aiprovidersettings",
            name="stable_horde_image_quality_approved",
            field=models.BooleanField(default=False),
        ),
    ]
