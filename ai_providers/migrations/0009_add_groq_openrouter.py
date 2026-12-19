from django.db import migrations, models


PROVIDER_CHOICES = [
    ("gemini", "Google Gemini"),
    ("openai", "OpenAI"),
    ("groq", "Groq"),
    ("openrouter", "OpenRouter"),
]


def add_missing_provider_flags(apps, schema_editor):
    """Add provider flags only when an existing database does not have them.

    Some development databases already contain these columns from an earlier
    provider-expansion migration history. Keep fresh databases migratable while
    avoiding duplicate-column failures on those existing databases.
    """
    model = apps.get_model("ai_providers", "AIProviderSettings")
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        existing_columns = {
            column.name
            for column in connection.introspection.get_table_description(
                cursor, model._meta.db_table
            )
        }

    fields = (
        ("groq_enabled", "Allow users to select Groq."),
        ("openrouter_enabled", "Allow users to select OpenRouter."),
    )
    for name, help_text in fields:
        if name in existing_columns:
            continue
        field = models.BooleanField(default=False, help_text=help_text)
        field.set_attributes_from_name(name)
        schema_editor.add_field(model, field)


class Migration(migrations.Migration):
    dependencies = [
        ("ai_providers", "0008_pollinations_rate_limit_state"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    add_missing_provider_flags,
                    reverse_code=migrations.RunPython.noop,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name="aiprovidersettings",
                    name="groq_enabled",
                    field=models.BooleanField(
                        default=False,
                        help_text="Allow users to select Groq.",
                    ),
                ),
                migrations.AddField(
                    model_name="aiprovidersettings",
                    name="openrouter_enabled",
                    field=models.BooleanField(
                        default=False,
                        help_text="Allow users to select OpenRouter.",
                    ),
                ),
                migrations.AlterField(
                    model_name="aiprovidersettings",
                    name="default_provider",
                    field=models.CharField(
                        choices=PROVIDER_CHOICES,
                        default="gemini",
                        max_length=20,
                    ),
                ),
                migrations.AlterField(
                    model_name="aiproviderpreference",
                    name="default_provider",
                    field=models.CharField(
                        choices=PROVIDER_CHOICES,
                        default="gemini",
                        max_length=20,
                    ),
                ),
                migrations.AlterField(
                    model_name="aiusagerecord",
                    name="provider",
                    field=models.CharField(
                        choices=PROVIDER_CHOICES + [
                            ("cloudflare", "Cloudflare Workers AI"),
                            ("pollinations", "Pollinations"),
                            ("stable_horde", "Stable Horde"),
                        ],
                        max_length=20,
                    ),
                ),
            ],
        ),
    ]
