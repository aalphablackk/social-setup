from django.conf import settings

from ai_providers.models import AIProviderPreference, AIProviderSettings
from ai_providers.compatible import FreeFirstProvider, OpenAICompatibleProvider, configured_free_candidates, ollama_endpoint_available
from ai_providers.services import (
    GeminiProvider, OpenAIProvider, GeminiImageProvider, OpenAIImageProvider,
)
from ai_providers.image_services import (
    CloudflareImageProvider, PollinationsImageProvider, StableHordeImageProvider, AutoFreeImageProvider,
)


PROVIDERS = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
    "groq": lambda: OpenAICompatibleProvider("groq"),
    "openrouter": lambda: OpenAICompatibleProvider("openrouter"),
    "freellmapi": lambda: OpenAICompatibleProvider("freellmapi"),
    "ollama": lambda: OpenAICompatibleProvider("ollama"),
    "auto_free": FreeFirstProvider,
}

IMAGE_PROVIDERS = {
    "auto_free": AutoFreeImageProvider,
    "gemini": GeminiImageProvider,
    "openai": OpenAIImageProvider,
    "cloudflare": CloudflareImageProvider,
    "pollinations": PollinationsImageProvider,
    "stable_horde": StableHordeImageProvider,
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
    for key, label in (("groq", "Groq"), ("openrouter", "OpenRouter"), ("freellmapi", "FreeLLMAPI"), ("ollama", "Ollama")):
        if getattr(provider_settings, f"{key}_enabled", False):
            enabled[key] = label
    if configured_free_candidates():
        enabled["auto_free"] = "Automatic (free providers only)"
    return enabled



def get_available_providers():
    """Return providers enabled by an administrator and configured with credentials."""
    enabled = get_enabled_providers()
    available = {}
    for key, label in enabled.items():
        if key == "auto_free":
            available[key] = label
        elif key == "ollama":
            if getattr(settings, "OLLAMA_MODEL", "") and ollama_endpoint_available():
                available[key] = label
        elif (
            getattr(settings, f"{key.upper()}_API_KEY", "")
            and getattr(settings, f"{key.upper()}_BASE_URL", "")
            and getattr(settings, f"{key.upper()}_MODEL", "")
        ):
            available[key] = label
        elif key in ("gemini", "openai") and getattr(settings, f"{key.upper()}_API_KEY", ""):
            available[key] = label
    return available



def get_available_image_providers():
    """Return only enabled image providers with their required free-route configuration."""
    provider_settings = get_provider_settings()
    available = {}
    if provider_settings.gemini_enabled and getattr(settings, "GEMINI_API_KEY", ""):
        available["gemini"] = "Google Gemini"
    if provider_settings.openai_enabled and getattr(settings, "OPENAI_API_KEY", ""):
        available["openai"] = "OpenAI"
    if (
        provider_settings.cloudflare_image_enabled
        and provider_settings.cloudflare_image_quality_approved
        and getattr(settings, "CLOUDFLARE_ACCOUNT_ID", "")
        and getattr(settings, "CLOUDFLARE_API_TOKEN", "")
        and getattr(settings, "CLOUDFLARE_WORKERS_FREE_ONLY", False)
    ):
        available["cloudflare"] = "Cloudflare Workers AI"
    if (
        provider_settings.pollinations_image_enabled
        and provider_settings.pollinations_image_quality_approved
        and getattr(settings, "POLLINATIONS_CLASSIC_FREE_ENABLED", False)
    ):
        available["pollinations"] = "Pollinations (classic free API)"
    if provider_settings.stable_horde_image_enabled and provider_settings.stable_horde_image_quality_approved:
        available["stable_horde"] = "Stable Horde"
    return available


def get_automatic_free_image_providers():
    """Return the free providers eligible for automatic routing, respecting privacy opt-ins."""
    available = get_available_image_providers()
    names = ["cloudflare", "pollinations"]
    if getattr(settings, "STABLE_HORDE_AUTO_FALLBACK_ENABLED", False):
        names.append("stable_horde")
    return {name: available[name] for name in names if name in available}


def get_provider_model_name(provider_name):
    """Return the configured text model ID to snapshot on a generation job."""
    if provider_name not in PROVIDERS:
        raise ValueError("Unsupported AI provider.")
    defaults = {
        "gemini": "gemini-3.8-flash",
        "openai": "gpt-5.6",
        "groq": getattr(settings, "GROQ_MODEL", ""),
        "openrouter": getattr(settings, "OPENROUTER_MODEL", ""),
        "freellmapi": getattr(settings, "FREELLMAPI_MODEL", ""),
        "ollama": getattr(settings, "OLLAMA_MODEL", ""),
        "auto_free": "automatic-free",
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

    provider_settings = get_provider_settings()
    preference, _created = AIProviderPreference.objects.get_or_create(
        user=user,
        defaults={
            "default_provider": provider_settings.default_provider,
            "default_image_provider": provider_settings.default_image_provider,
        },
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

    return provider_class() if callable(provider_class) else provider_class



def get_image_model_name(provider_name):
    """Return the configured image model ID for the selected provider."""
    if provider_name not in IMAGE_PROVIDERS:
        raise ValueError("Unsupported image provider.")
    defaults = {
        "auto_free": "automatic-free",
        "gemini": "gemini-3.1-flash-image",
        "openai": "gpt-image-2.6-flare",
        "cloudflare": "@cf/black-forest-labs/flux-1-schnell",
        "pollinations": "sana",
        "stable_horde": "worker-selected",
    }
    return getattr(settings, f"{provider_name.upper()}_IMAGE_MODEL", defaults[provider_name])


def resolve_image_provider_name(*, user=None, operation="carousel_visuals", provider_name=None):
    """Resolve an image provider without consulting text-provider preferences."""
    if provider_name:
        selected = provider_name
    elif user is not None:
        preference = get_user_provider_preference(user)
        selected = preference.image_operation_overrides.get(
            operation, preference.default_image_provider
        )
    else:
        selected = get_provider_settings().default_image_provider
    available = get_available_image_providers()
    if selected == "auto_free":
        if not get_automatic_free_image_providers():
            raise ValueError(
                "No verified free image provider is currently available. Enable a free provider or choose an existing provider manually."
            )
        return "auto_free"
    if selected not in available:
        raise ValueError(
            "The selected image provider is disabled or unavailable. Check its configuration and free-tier eligibility."
        )
    if selected not in IMAGE_PROVIDERS:
        raise ValueError("The selected provider does not support image generation.")
    return selected


def get_ai_image_provider(provider_name=None, *, user=None, operation="carousel_visuals"):
    """Instantiate the image provider selected by the independent image preferences."""
    selected = resolve_image_provider_name(
        user=user, operation=operation, provider_name=provider_name
    )
    return AutoFreeImageProvider() if selected == "auto_free" else IMAGE_PROVIDERS[selected]()
