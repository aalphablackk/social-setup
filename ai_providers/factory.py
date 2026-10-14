from ai_providers.models import AIProviderSettings
from ai_providers.services import GeminiProvider, OpenAIProvider


PROVIDERS = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
}


def get_provider_settings():
    settings_obj = AIProviderSettings.objects.first()

    if settings_obj is None:
        settings_obj = AIProviderSettings.objects.create()

    return settings_obj


def get_enabled_providers():
    provider_settings = get_provider_settings()

    enabled = {}

    if provider_settings.gemini_enabled:
        enabled["gemini"] = "Google Gemini"

    if provider_settings.openai_enabled:
        enabled["openai"] = "OpenAI"

    return enabled


def get_ai_provider(provider_name=None):
    provider_settings = get_provider_settings()

    selected = provider_name or provider_settings.default_provider
    enabled = get_enabled_providers()

    if selected not in enabled:
        raise ValueError(
            "The selected AI provider is disabled or unavailable."
        )

    provider_class = PROVIDERS.get(selected)

    if provider_class is None:
        raise ValueError("Unsupported AI provider.")

    return provider_class()
