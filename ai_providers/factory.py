from django.conf import settings

from ai_providers.models import AIProviderPreference, AIProviderSettings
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



def get_available_providers():
    """Return providers enabled by an administrator and configured with credentials."""
    enabled = get_enabled_providers()
    return {
        key: label
        for key, label in enabled.items()
        if getattr(settings, f"{key.upper()}_API_KEY", "")
    }



def get_provider_model_name(provider_name):
    """Return the configured text model ID to snapshot on a generation job."""
    if provider_name not in PROVIDERS:
        raise ValueError("Unsupported AI provider.")
    defaults = {
        "gemini": "gemini-3.8-flash",
        "openai": "gpt-5.6",
    }
    return getattr(
        settings,
        f"{provider_name.upper()}_MODEL",
        defaults[provider_name],
    )


def get_user_provider_preference(user):
    """Return the user's preference, inheriting the current site default once."""
    if not user or not getattr(user, "is_authenticated", False):
        raise ValueError("Sign in to manage your AI provider preference.")

    site_default = get_provider_settings().default_provider
    preference, _created = AIProviderPreference.objects.get_or_create(
        user=user,
        defaults={"default_provider": site_default},
    )
    return preference


def resolve_ai_provider_name(*, user=None, operation=None, provider_name=None):
    """Resolve an explicit choice, operation override, user default, then site default."""
    if provider_name:
        selected = provider_name
    elif user is not None:
        preference = get_user_provider_preference(user)
        selected = preference.provider_for(operation)
    else:
        selected = get_provider_settings().default_provider

    available = get_available_providers()
    if selected not in available:
        raise ValueError(
            "The selected AI provider is disabled or missing its server-side API key."
        )
    if selected not in PROVIDERS:
        raise ValueError("Unsupported AI provider.")
    return selected


def get_ai_provider(provider_name=None, *, user=None, operation=None):
    selected = resolve_ai_provider_name(
        user=user,
        operation=operation,
        provider_name=provider_name,
    )
    provider_class = PROVIDERS.get(selected)

    if provider_class is None:
        raise ValueError("Unsupported AI provider.")

    return provider_class()
