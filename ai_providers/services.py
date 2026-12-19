import base64
import binascii
import logging
from decimal import Decimal

from django.conf import settings
from google import genai
from google.genai import errors
from openai import OpenAI


logger = logging.getLogger(__name__)


def _usage_value(usage, name):
    if usage is None:
        return None
    if isinstance(usage, dict):
        return usage.get(name)
    return getattr(usage, name, None)


def _usage_context_fields(usage_context):
    """Return deletion-safe identifiers for the usage ledger."""
    context = usage_context if isinstance(usage_context, dict) else {}
    fields = {}
    for key, field in (
        ("user_id", "user_id_snapshot"),
        ("brand_id", "brand_id_snapshot"),
        ("content_draft_id", "content_draft_id_snapshot"),
        ("content_generation_job_id", "content_generation_job_id_snapshot"),
        ("carousel_visual_job_id", "carousel_visual_job_id_snapshot"),
    ):
        value = context.get(key)
        fields[field] = str(value)[:64] if value is not None else ""
    return fields


def _record_usage(
    provider,
    model,
    task_type,
    research_run,
    usage,
    usage_context=None,
):
    """Persist provider-reported token usage without failing the AI request."""
    input_tokens = _usage_value(
        usage,
        "prompt_token_count" if provider == "gemini" else ("prompt_tokens" if provider in {"groq", "openrouter"} else "input_tokens"),
    )
    output_tokens = _usage_value(
        usage,
        "candidates_token_count" if provider == "gemini" else ("completion_tokens" if provider in {"groq", "openrouter"} else "output_tokens"),
    )
    total_tokens = _usage_value(usage, "total_token_count")
    if total_tokens is None and provider in {"groq", "openrouter"}:
        total_tokens = _usage_value(usage, "total_tokens")
    if total_tokens is None:
        total_tokens = _usage_value(usage, "total_tokens")

    if provider == "gemini":
        cached_input_tokens = _usage_value(
            usage,
            "cached_content_token_count",
        )
    else:
        input_details = _usage_value(usage, "input_tokens_details")
        cached_input_tokens = _usage_value(input_details, "cached_tokens")

    try:
        input_tokens = int(input_tokens) if input_tokens is not None else None
        output_tokens = int(output_tokens) if output_tokens is not None else None
        total_tokens = (
            int(total_tokens)
            if total_tokens is not None
            else (
                input_tokens + output_tokens
                if input_tokens is not None and output_tokens is not None
                else None
            )
        )
        cached_input_tokens = (
            int(cached_input_tokens)
            if cached_input_tokens is not None
            else None
        )
    except (TypeError, ValueError):
        logger.warning("AI provider returned invalid token usage metadata.")
        return

    # Cached tokens are included in provider-reported input totals. If the
    # provider omits the cached-token breakdown, do not guess at a cost.
    if cached_input_tokens is not None and (
        cached_input_tokens < 0
        or input_tokens is None
        or cached_input_tokens > input_tokens
    ):
        logger.warning("AI provider returned invalid cached-input token metadata.")
        cached_input_tokens = None

    input_rate = getattr(
        settings,
        f"{provider.upper()}_INPUT_COST_PER_MILLION",
        None,
    )
    cached_input_rate = getattr(
        settings,
        f"{provider.upper()}_CACHED_INPUT_COST_PER_MILLION",
        None,
    )
    output_rate = getattr(
        settings,
        f"{provider.upper()}_OUTPUT_COST_PER_MILLION",
        None,
    )
    estimated_cost = None

    configured_primary_model = getattr(
        settings,
        f"{provider.upper()}_MODEL",
        None,
    )
    can_price_cached_input = (
        cached_input_tokens == 0 or cached_input_rate is not None
    )
    if (
        model == configured_primary_model
        and input_tokens is not None
        and output_tokens is not None
        and cached_input_tokens is not None
        and input_rate is not None
        and output_rate is not None
        and can_price_cached_input
    ):
        uncached_input_tokens = input_tokens - cached_input_tokens
        input_cost = (
            Decimal(uncached_input_tokens) * Decimal(str(input_rate))
            + Decimal(cached_input_tokens) * Decimal(str(cached_input_rate or 0))
        )
        estimated_cost = (
            input_cost + Decimal(output_tokens) * Decimal(str(output_rate))
        ) / Decimal(1_000_000)
    try:
        # Import lazily so provider initialization stays independent of
        # Django model loading and usage logging can never break generation.
        from ai_providers.models import AIUsageRecord

        AIUsageRecord.objects.create(
            provider=provider,
            model_name=model,
            task_type=task_type,
            research_run=research_run,
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=estimated_cost,
            usage_kind=AIUsageRecord.UsageKind.TEXT,
            **_usage_context_fields(usage_context),
        )
    except Exception:
        logger.exception(
            "Could not save AI usage metadata for provider=%s model=%s.",
            provider,
            model,
        )


def _record_image_usage(provider, model, task_type, usage_context=None, quota_units=None):
    """Record one successful image-provider request; cost stays unknown."""
    try:
        from ai_providers.models import AIUsageRecord
        AIUsageRecord.objects.create(
            provider=provider,
            model_name=model,
            task_type=task_type,
            usage_kind=AIUsageRecord.UsageKind.IMAGE,
            image_count=1,
            estimated_cost_usd=None,
            quota_units=quota_units,
            **_usage_context_fields(usage_context),
        )
    except Exception:
        logger.exception(
            "Could not save image usage metadata for provider=%s model=%s.",
            provider,
            model,
        )


class GeminiProvider:
    def __init__(self):
        api_key = settings.GEMINI_API_KEY

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        self.client = genai.Client(api_key=api_key)

    def _generate_with_model(
        self,
        prompt,
        model,
        task_type="general",
        research_run=None,
        usage_context=None,
    ):
        # Huey owns transient retries for a complete research run. Keeping
        # provider calls single-attempt prevents nested retry multiplication.
        response = self.client.models.generate_content(
            model=model,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
            },
        )

        text = response.text
        if not text or not text.strip():
            raise ValueError("Gemini returned an empty response.")

        _record_usage(
            provider="gemini",
            model=model,
            task_type=task_type,
            research_run=research_run,
            usage=getattr(response, "usage_metadata", None),
            usage_context=usage_context,
        )
        return text.strip()

    def generate_text(
        self,
        prompt,
        *,
        task_type="general",
        research_run=None,
        model=None,
        usage_context=None,
    ):
        primary_model = model or getattr(
            settings,
            "GEMINI_MODEL",
            "gemini-3.8-flash",
        )
        # A queued content job pins its selected model. Do not change that
        # model underneath the job; legacy/unpinned calls may use the
        # explicitly configured same-provider fallback.
        fallback_model = "" if model else getattr(
            settings,
            "GEMINI_FALLBACK_MODEL",
            "",
        )

        try:
            return self._generate_with_model(
                prompt,
                primary_model,
                task_type=task_type,
                research_run=research_run,
                usage_context=usage_context,
            )
        except errors.ServerError:
            if not fallback_model or fallback_model == primary_model:
                raise

            # A fallback is attempted only when explicitly configured.
            return self._generate_with_model(
                prompt,
                fallback_model,
                task_type=task_type,
                research_run=research_run,
                usage_context=usage_context,
            )


class OpenAIProvider:
    def __init__(self):
        api_key = settings.OPENAI_API_KEY

        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        # Retry policy belongs to the research queue, not the SDK.
        self.client = OpenAI(api_key=api_key, max_retries=0)

    def generate_text(
        self,
        prompt,
        *,
        task_type="general",
        research_run=None,
        model=None,
        usage_context=None,
    ):
        model = model or getattr(settings, "OPENAI_MODEL", "gpt-5.6")
        response = self.client.responses.create(
            model=model,
            input=prompt,
            text={
                "format": {
                    "type": "json_object",
                }
            },
        )

        text = response.output_text
        if not text or not text.strip():
            raise ValueError("OpenAI returned an empty response.")

        _record_usage(
            provider="openai",
            model=model,
            task_type=task_type,
            research_run=research_run,
            usage=getattr(response, "usage", None),
            usage_context=usage_context,
        )
        return text.strip()


class OpenAICompatibleProvider:
    """Adapter for OpenAI-compatible hosted text APIs (Groq and OpenRouter)."""

    def __init__(self, provider_name):
        self.provider_name = provider_name
        prefix = provider_name.upper()
        api_key = getattr(settings, f"{prefix}_API_KEY", "")
        base_url = getattr(settings, f"{prefix}_BASE_URL", "")
        if not api_key:
            raise ValueError(f"{prefix}_API_KEY is not configured.")
        if not base_url:
            raise ValueError(f"{prefix}_BASE_URL is not configured.")
        self.client = OpenAI(api_key=api_key, base_url=base_url, max_retries=0)

    def generate_text(
        self, prompt, *, task_type="general", research_run=None,
        model=None, usage_context=None,
    ):
        prefix = self.provider_name.upper()
        selected_model = model or getattr(settings, f"{prefix}_MODEL", "")
        if not selected_model:
            raise ValueError(f"{prefix}_MODEL is not configured.")
        selected_model = selected_model.strip()
        if self.provider_name == "openrouter" and getattr(
            settings, "OPENROUTER_FREE_ONLY", True
        ):
            normalized_model = selected_model.strip()
            if normalized_model != "openrouter/free" and not normalized_model.endswith(":free"):
                raise ValueError(
                    "OpenRouter is configured for free-only usage. Select "
                    "'openrouter/free' or a model ID ending in ':free'. "
                    "Set OPENROUTER_FREE_ONLY=False only when paid usage is intentional."
                )
        request = {
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        }
        try:
            response = self.client.chat.completions.create(**request)
        except Exception as exc:
            # Some Groq model/route combinations reject constrained JSON
            # generation with json_validate_failed. Retry once without the
            # provider-side constraint; Workbeam still validates the JSON
            # contract before persisting a content package.
            if (
                self.provider_name != "groq"
                or getattr(exc, "code", None) != "json_validate_failed"
            ):
                raise
            logger.warning(
                "Groq rejected constrained JSON generation; retrying once "
                "without response_format for model=%s.",
                selected_model,
            )
            request.pop("response_format")
            response = self.client.chat.completions.create(**request)
        message = response.choices[0].message if response.choices else None
        text = getattr(message, "content", None) if message else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{self.provider_name} returned an empty response.")
        _record_usage(
            provider=self.provider_name,
            model=selected_model,
            task_type=task_type,
            research_run=research_run,
            usage=getattr(response, "usage", None),
            usage_context=usage_context,
        )
        return text.strip()


class GroqProvider(OpenAICompatibleProvider):
    def __init__(self):
        super().__init__("groq")


class OpenRouterProvider(OpenAICompatibleProvider):
    def __init__(self):
        super().__init__("openrouter")



class GeminiImageProvider:
    """Generate a single image with Gemini's native image model."""

    def __init__(self):
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        self.client = genai.Client(api_key=api_key)

    def generate_image(self, prompt, *, model=None, usage_context=None):
        selected_model = model or getattr(
            settings, "GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image"
        )
        interaction = self.client.interactions.create(
            model=selected_model,
            input=prompt,
            response_format={
                "type": "image",
                "mime_type": "image/png",
                "aspect_ratio": "4:5",
                "image_size": "1K",
            },
        )
        output = getattr(interaction, "output_image", None)
        encoded = getattr(output, "data", None) if output else None
        if not encoded:
            raise ValueError("Gemini did not return an image.")
        try:
            image_bytes = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Gemini returned an invalid image payload.") from exc
        _record_image_usage("gemini", selected_model, "carousel_visuals", usage_context)
        return image_bytes


class OpenAIImageProvider:
    """Generate a single image with OpenAI's Images API."""

    def __init__(self):
        api_key = settings.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")
        self.client = OpenAI(api_key=api_key, max_retries=0)

    def generate_image(self, prompt, *, model=None, usage_context=None):
        selected_model = model or getattr(
            settings, "OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare"
        )
        response = self.client.images.generate(
            model=selected_model,
            prompt=prompt,
            size="1024x1536",
            quality="medium",
            output_format="png",
        )
        data = response.data[0].b64_json if response.data else None
        if not data:
            raise ValueError("OpenAI did not return an image.")
        try:
            image_bytes = base64.b64decode(data, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("OpenAI returned an invalid image payload.") from exc
        _record_image_usage("openai", selected_model, "carousel_visuals", usage_context)
        return image_bytes
