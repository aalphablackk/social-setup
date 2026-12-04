from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("research", "0015_researchrun_task_tracking"),
    ]

    operations = [
        migrations.AddField(
            model_name="researchrun",
            name="completed_queries",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="Queries whose search results have been saved for this run.",
            ),
        ),
    ]
