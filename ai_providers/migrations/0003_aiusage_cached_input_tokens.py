from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0002_aiusagerecord"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiusagerecord",
            name="cached_input_tokens",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
