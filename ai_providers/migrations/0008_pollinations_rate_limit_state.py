from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0007_image_provider_quality_gates"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiprovidersettings",
            name="pollinations_last_request_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
