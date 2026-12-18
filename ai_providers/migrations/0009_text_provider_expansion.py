from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("ai_providers", "0008_pollinations_rate_limit_state")]

    operations = [
        migrations.AddField("aiprovidersettings", "groq_enabled", models.BooleanField(default=False)),
        migrations.AddField("aiprovidersettings", "openrouter_enabled", models.BooleanField(default=False)),
        migrations.AddField("aiprovidersettings", "freellmapi_enabled", models.BooleanField(default=False)),
        migrations.AddField("aiprovidersettings", "ollama_enabled", models.BooleanField(default=False)),
        migrations.AlterField(
            "aiprovidersettings", "default_provider",
            models.CharField(max_length=20, default="gemini", choices=[
                ("auto_free", "Automatic (free providers only)"),
                ("gemini", "Google Gemini"), ("openai", "OpenAI"),
                ("groq", "Groq"), ("openrouter", "OpenRouter"),
                ("freellmapi", "FreeLLMAPI"), ("ollama", "Ollama (local endpoint)"),
            ]),
        ),
        migrations.AlterField(
            "aiproviderpreference", "default_provider",
            models.CharField(max_length=20, default="gemini", choices=[
                ("auto_free", "Automatic (free providers only)"),
                ("gemini", "Google Gemini"), ("openai", "OpenAI"),
                ("groq", "Groq"), ("openrouter", "OpenRouter"),
                ("freellmapi", "FreeLLMAPI"), ("ollama", "Ollama (local endpoint)"),
            ]),
        ),
        migrations.AlterField(
            "aiusagerecord", "provider",
            models.CharField(max_length=20, choices=[
                ("gemini", "Google Gemini"), ("openai", "OpenAI"),
                ("groq", "Groq"), ("openrouter", "OpenRouter"),
                ("freellmapi", "FreeLLMAPI"), ("ollama", "Ollama"),
                ("cloudflare", "Cloudflare Workers AI"),
                ("pollinations", "Pollinations"), ("stable_horde", "Stable Horde"),
            ]),
        ),
    ]
