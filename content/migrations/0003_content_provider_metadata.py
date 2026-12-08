from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("content", "0002_contentgenerationjob"),
    ]

    operations = [
        migrations.AddField(
            model_name="contentdraft",
            name="ai_provider",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name="contentdraft",
            name="ai_model",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="contentgenerationjob",
            name="provider_name",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name="contentgenerationjob",
            name="model_name",
            field=models.CharField(blank=True, max_length=120),
        ),
    ]
