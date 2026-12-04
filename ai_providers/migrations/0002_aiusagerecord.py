from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0001_initial"),
        ("research", "0015_researchrun_task_tracking"),
    ]

    operations = [
        migrations.CreateModel(
            name="AIUsageRecord",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "provider",
                    models.CharField(
                        choices=[
                            ("gemini", "Google Gemini"),
                            ("openai", "OpenAI"),
                        ],
                        max_length=20,
                    ),
                ),
                ("model_name", models.CharField(max_length=120)),
                ("task_type", models.CharField(default="general", max_length=60)),
                (
                    "input_tokens",
                    models.PositiveIntegerField(blank=True, null=True),
                ),
                (
                    "output_tokens",
                    models.PositiveIntegerField(blank=True, null=True),
                ),
                (
                    "total_tokens",
                    models.PositiveIntegerField(blank=True, null=True),
                ),
                (
                    "estimated_cost_usd",
                    models.DecimalField(
                        blank=True,
                        decimal_places=8,
                        max_digits=14,
                        null=True,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "research_run",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="ai_usage_records",
                        to="research.researchrun",
                    ),
                ),
            ],
            options={
                "verbose_name": "AI usage record",
                "verbose_name_plural": "AI usage records",
                "ordering": ["-created_at"],
            },
        ),
    ]
