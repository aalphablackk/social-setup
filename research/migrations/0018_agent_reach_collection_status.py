from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("research", "0017_researchrun_tavily_request_count")]

    operations = [
        migrations.AddField(
            model_name="researchrun",
            name="collection_status",
            field=models.JSONField(blank=True, default=dict, help_text="Per-run collector availability and fallback provenance; never stores credentials or cookies."),
        ),
        migrations.AlterField(
            model_name="researchrun",
            name="provider",
            field=models.CharField(
                max_length=20,
                default="gemini",
                help_text="Text provider used for this research run.",
                choices=[
                    ("auto_free", "Automatic (free providers only)"),
                    ("gemini", "Google Gemini"),
                    ("openai", "OpenAI"),
                    ("groq", "Groq"),
                    ("openrouter", "OpenRouter"),
                    ("freellmapi", "FreeLLMAPI"),
                    ("ollama", "Ollama"),
                ],
            ),
        ),
    ]
