from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("research", "0014_researchrun_provider"),
    ]

    operations = [
        migrations.AddField(
            model_name="researchrun",
            name="task_id",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="researchrun",
            name="attempt_count",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="researchrun",
            name="last_activity_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
