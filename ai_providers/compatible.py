"""OpenAI-compatible hosted text providers and guarded free-first routing.

Free eligibility is configuration-backed, not inferred from a provider brand.
Only explicitly allowlisted model IDs can enter automatic free routing.
"""
import logging
import requests
from django.conf import settings
from django.core.cache import cache

from ai_providers.services import _record_usage

logger = logging.getLogger(__name__)

PROVIDER_CONFIG = {
    "groq": ("GROQ_API_KEY", "GROQ_BASE_URL", "GROQ_MODEL"),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_BASE_URL", "OPENROUTER_MODEL"),
    "freellmapi": ("FREELLMAPI_API_KEY", "FREELLMAPI_BASE_URL", "FREELLMAPI_MODEL"),
    "ollama": ("OLLAMA_API_KEY", "OLLAMA_BASE_URL", "OLLAMA_MODEL"),
}


def _setting(name, default=""):
    return getattr(settings, name, default) or default


def _model_is_allowlisted(provider, model):
    values = _setting(f"{provider.upper()}_FREE_MODELS", ())
    if isinstance(values, str):
        values = [part.strip() for part in values.split(",") if part.strip()]
    return bool(model and model in set(values))


def ollama_endpoint_available():
    base_url = _setting("OLLAMA_BASE_URL")
    if not base_url or _setting("VERCEL_DEPLOYMENT", False):
        return False
    try:
        response = requests.get(base_url.rstrip("/") + "/models", timeout=(1, 2))
        return response.status_code == 200
    except requests.RequestException:
        return False


def configured_free_candidates():
    """Return configured free candidates; does not claim live quota availability."""
    order = _setting("FREE_AI_PROVIDER_ORDER", "ollama,freellmapi,groq,openrouter,gemini")
    if isinstance(order, str):
        order = [part.strip().lower() for part in order.split(",") if part.strip()]
    from ai_providers.models import AIProviderSettings

    admin = AIProviderSettings.objects.first()
    if admin is None:
        return []
    admin_enabled = {
        "gemini": admin.gemini_enabled,
        "groq": admin.groq_enabled,
        "openrouter": admin.openrouter_enabled,
        "freellmapi": admin.freellmapi_enabled,
        "ollama": admin.ollama_enabled,
    }
    candidates = []
    for provider in order:
        if not admin_enabled.get(provider, False):
            continue
        if provider not in PROVIDER_CONFIG and provider != "gemini":
            continue
        if provider == "gemini":
            model = _setting("GEMINI_MODEL", "gemini-3.8-flash")
            if _setting("GEMINI_FREE_TIER_CONFIRMED", False) and _model_is_allowlisted("gemini", model) and _setting("GEMINI_API_KEY"):
                candidates.append((provider, model))
            continue
        key_name, base_name, model_name = PROVIDER_CONFIG[provider]
        model = _setting(model_name)
        key = _setting(key_name)
        base_url = _setting(base_name)
        if provider == "ollama":
            if _setting("VERCEL_DEPLOYMENT", False):
                continue
            key = key or "ollama"
            configured = bool(model and ollama_endpoint_available())
        else:
            configured = bool(key and base_url and _setting(f"{provider.upper()}_FREE_TIER_CONFIRMED", False))
        if configured and _model_is_allowlisted(provider, model):
            candidates.append((provider, model))
    return candidates


class OpenAICompatibleProvider:
    """Small, bounded, OpenAI-compatible chat-completions adapter."""

    def __init__(self, provider):
        if provider not in PROVIDER_CONFIG:
            raise ValueError("Unsupported compatible text provider.")
        self.provider = provider
        key_name, base_name, model_name = PROVIDER_CONFIG[provider]
        self.api_key = _setting(key_name) or ("ollama" if provider == "ollama" else "")
        self.base_url = _setting(base_name) or (
            "http://127.0.0.1:11434/v1" if provider == "ollama" else ""
        )
        self.model = _setting(model_name)
        if not self.base_url or not self.model or (provider != "ollama" and not self.api_key):
            raise ValueError(f"{provider} is not configured with an endpoint, model and credentials.")

    def generate_text(self, prompt, *, task_type="general", research_run=None, model=None, usage_context=None):
        selected_model = model or self.model
        if not selected_model:
            raise ValueError(f"{self.provider} model is not configured.")
        if self.provider == "openrouter" and getattr(
            settings, "OPENROUTER_FREE_ONLY", True
        ):
            if selected_model != "openrouter/free" and not selected_model.endswith(":free"):
                raise ValueError(
                    "OpenRouter is configured for free-only usage. Select "
                    "'openrouter/free' or a model ID ending in ':free'. "
                    "Set OPENROUTER_FREE_ONLY=False only when paid usage is intentional."
                )
        url = self.base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = _setting("OPENROUTER_SITE_URL", "https://workbeam.app")
            headers["X-Title"] = "Workbeam"
        request_payload = {
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt}],
            **({"response_format": {"type": "json_object"}} if self.provider != "freellmapi" else {}),
        }
        response = requests.post(
            url,
            headers=headers,
            json=request_payload,
            timeout=(8, 90),
        )
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            # Some Groq model/route combinations reject constrained JSON
            # generation with json_validate_failed. Retry once without the
            # provider-side constraint; Workbeam's consumers still validate
            # the returned JSON before saving research or content.
            error_code = None
            try:
                error_payload = response.json()
                error_code = (
                    error_payload.get("error", {}).get("code")
                    if isinstance(error_payload, dict)
                    and isinstance(error_payload.get("error"), dict)
                    else None
                )
            except (ValueError, TypeError):
                pass
            if self.provider != "groq" or error_code != "json_validate_failed":
                raise
            logger.warning(
                "Groq rejected constrained JSON generation; retrying once "
                "without response_format for model=%s.",
                selected_model,
            )
            retry_payload = request_payload.copy()
            retry_payload.pop("response_format", None)
            response = requests.post(
                url,
                headers=headers,
                json=retry_payload,
                timeout=(8, 90),
            )
            response.raise_for_status()
        payload = response.json()
        choices = payload.get("choices") or []
        text = (choices[0].get("message") or {}).get("content") if choices else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{self.provider} returned an empty response.")
        usage = payload.get("usage") or {}
        _record_usage(
            provider=self.provider,
            model=selected_model,
            task_type=task_type,
            research_run=research_run,
            usage={
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
                "total_tokens": usage.get("total_tokens"),
            },
            usage_context=usage_context,
        )
        return text.strip()


class FreeFirstProvider:
    """Try only explicitly allowlisted free models; never falls back to paid APIs."""

    def generate_text(self, prompt, *, task_type="general", research_run=None, model=None, usage_context=None):
        candidates = configured_free_candidates()
        if not candidates:
            raise RuntimeError(
                "No verified free text model is configured. Add a provider endpoint, "
                "credentials and an explicit free-model allowlist. No paid fallback was attempted."
            )
        failures = []
        allow_cross_provider = _setting("FREE_AI_CROSS_PROVIDER_FALLBACK_ENABLED", False)
        for index, (provider, candidate_model) in enumerate(candidates):
            if model and model not in (candidate_model, "automatic-free"):
                continue
            cooldown_key = f"workbeam:free-ai-cooldown:{provider}:{candidate_model}"
            if cache.get(cooldown_key):
                failures.append(f"{provider}(cooldown)")
                continue
            try:
                if provider == "gemini":
                    from ai_providers.services import GeminiProvider
                    adapter = GeminiProvider()
                else:
                    adapter = OpenAICompatibleProvider(provider)
                result = adapter.generate_text(
                    prompt,
                    task_type=task_type,
                    research_run=research_run,
                    model=candidate_model,
                    usage_context=usage_context,
                )
                cache.delete(cooldown_key)
                return result
            except Exception as exc:
                # Provider quota and transient errors temporarily cool down the
                # exact provider/model pair across requests where cache is shared.
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status == 429:
                    cache.set(cooldown_key, True, timeout=300)
                elif status in (402, 403):
                    cache.set(cooldown_key, True, timeout=3600)
                elif status in (500, 502, 503, 504):
                    cache.set(cooldown_key, True, timeout=60)
                # Do not log prompt contents or credentials.
                logger.warning("Free text provider %s model %s failed (status=%s, error=%s).", provider, candidate_model, status, type(exc).__name__)
                failures.append(provider)
                if not allow_cross_provider:
                    break
        raise RuntimeError(
            "All configured free text providers are unavailable or exhausted "
            f"({', '.join(failures)}). No paid fallback was attempted."
        )
