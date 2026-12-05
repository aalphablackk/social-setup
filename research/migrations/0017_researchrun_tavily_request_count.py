from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("research", "0016_researchrun_completed_queries"),
    ]

    operations = [
        migrations.AddField(
            model_name="researchrun",
            name="tavily_request_count",
            field=models.PositiveIntegerField(
                default=0,
                help_text="Number of Tavily search requests attempted for this run.",
            ),
        ),
    ]
