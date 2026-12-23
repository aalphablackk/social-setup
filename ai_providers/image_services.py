"""Hosted image-generation adapters with explicit free-route boundaries."""
import base64
import binascii
import logging
import json
import time
from datetime import timedelta
from math import ceil
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from ai_providers.models import AIProviderSettings
from io import BytesIO
from urllib.parse import quote, urljoin, urlparse

import requests
from PIL import Image, UnidentifiedImageError
from django.conf import settings

from ai_providers.services import _record_image_usage

logger = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 25 * 1024 * 1024
REQUEST_TIMEOUT = (10, 120)


def _read_bounded_response(response, *, max_bytes=MAX_IMAGE_BYTES):
    """Read an HTTP response incrementally and reject oversized payloads."""
    try:
        content_length = response.headers.get("Content-Length") if hasattr(response, "headers") else None
        if isinstance(content_length, str) and content_length.isdigit() and int(content_length) > max_bytes:
            raise ValueError("The image provider returned an oversized response.")
        chunks = []
        total = 0
        iterator_method = getattr(type(response), "iter_content", None)
        iterator = response.iter_content(chunk_size=64 * 1024) if callable(iterator_method) else (getattr(response, "content", b""),)
        for chunk in iterator:
            if not isinstance(chunk, (bytes, bytearray)):
                raise ValueError("The image provider returned an invalid response body.")
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                raise ValueError("The image provider returned an oversized response.")
            chunks.append(bytes(chunk))
        return b"".join(chunks)
    finally:
        close = getattr(response, "close", None)
        if callable(close):
            close()


def _validate_image(data):
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError("The image provider returned an empty or oversized image.")
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > 25_000_000:
                raise ValueError("The image provider returned an image that is too large.")
            image.load()
            output = BytesIO()
            image.convert("RGB").save(output, format="PNG", optimize=True)
            return output.getvalue()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The image provider returned an unreadable image.") from exc


class CloudflareImageProvider:
    """Cloudflare FLUX.1 schnell, enabled only for an explicitly Free-plan account."""

    model_name = "@cf/black-forest-labs/flux-1-schnell"
    steps = 8
    estimated_neurons_per_image = Decimal("96.00")

    @classmethod
    def _reserve_daily_quota(cls):
        # FLUX.1 schnell is billed at 4.8 neurons per 512x512 tile plus
        # 9.6 neurons per step. Its documented endpoint controls steps only;
        # its generated dimensions are not caller-selectable.
        configured_limit = int(getattr(settings, "CLOUDFLARE_IMAGE_DAILY_NEURON_LIMIT", 9000))
        daily_limit = min(max(configured_limit, 0), 10000)
        if daily_limit < cls.estimated_neurons_per_image:
            raise RuntimeError("The configured Cloudflare daily image budget is too small for one image.")
        with transaction.atomic():
            provider_settings = AIProviderSettings.objects.select_for_update().get(pk=1)
            today = timezone.now().date()
            if provider_settings.cloudflare_usage_date != today:
                provider_settings.cloudflare_usage_date = today
                provider_settings.cloudflare_neurons_used = Decimal("0")
            next_total = provider_settings.cloudflare_neurons_used + cls.estimated_neurons_per_image
            if next_total > Decimal(daily_limit):
                raise RuntimeError("Cloudflare's configured free daily image quota is exhausted.")
            provider_settings.cloudflare_neurons_used = next_total
            provider_settings.save(update_fields=[
                "cloudflare_usage_date", "cloudflare_neurons_used"
            ])

    def generate_image(self, prompt, *, model=None, usage_context=None):
        account_id = getattr(settings, "CLOUDFLARE_ACCOUNT_ID", "")
        token = getattr(settings, "CLOUDFLARE_API_TOKEN", "")
        if not (
            account_id and token
            and getattr(settings, "CLOUDFLARE_WORKERS_FREE_ONLY", False)
        ):
            raise ValueError("Cloudflare image generation is not configured for Workers Free.")
        selected_model = model or self.model_name
        if selected_model != self.model_name:
            raise ValueError("Only the verified FLUX.1 schnell model is allowed in free-only mode.")
        endpoint = (
            f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
            f"/ai/run/{self.model_name}"
        )
        if len(prompt) > 2048:
            raise ValueError("The prompt exceeds Cloudflare FLUX.1 schnell's 2048-character limit.")
        self._reserve_daily_quota()
        response = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"prompt": prompt, "steps": self.steps},
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()
        result = (json.loads(_read_bounded_response(response)) or {}).get("result") or {}
        encoded = result.get("image")
        if not encoded:
            raise ValueError("Cloudflare did not return an image payload.")
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Cloudflare returned an invalid image payload.") from exc
        image = _validate_image(data)
        _record_image_usage(
            "cloudflare", selected_model, "carousel_visuals", usage_context,
            quota_units=self.estimated_neurons_per_image,
        )
        return image


class ImageProviderCooldown(RuntimeError):
    """A local quota slot is temporarily unavailable; no request was sent."""

    def __init__(self, retry_after):
        self.retry_after = max(1, ceil(retry_after))
        super().__init__("The image provider is waiting for its next available request slot.")


class PollinationsImageProvider:
    """Pollinations classic public image endpoint, not its credit-based API."""

    model_name = "sana"

    @staticmethod
    def _reserve_rate_limit_slot():
        with transaction.atomic():
            provider_settings = AIProviderSettings.objects.select_for_update().get(pk=1)
            now = timezone.now()
            last_request = provider_settings.pollinations_last_request_at
            if last_request and now < last_request + timedelta(seconds=45):
                raise ImageProviderCooldown((last_request + timedelta(seconds=45) - now).total_seconds())
            provider_settings.pollinations_last_request_at = now
            provider_settings.save(update_fields=["pollinations_last_request_at"])

    def generate_image(self, prompt, *, model=None, usage_context=None):
        if not getattr(settings, "POLLINATIONS_CLASSIC_FREE_ENABLED", False):
            raise ValueError("The Pollinations classic free endpoint is not enabled.")
        selected_model = model or self.model_name
        if selected_model != self.model_name:
            raise ValueError("Only the classic free Pollinations model is allowed.")
        self._reserve_rate_limit_slot()
        endpoint = f"https://image.pollinations.ai/prompt/{quote(prompt, safe='')}"
        response = requests.get(
            endpoint,
            params={"width": 614, "height": 768},
            headers={"Accept": "image/*", "User-Agent": "Workbeam/1.0"},
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()
        image = _validate_image(_read_bounded_response(response))
        _record_image_usage("pollinations", selected_model, "carousel_visuals", usage_context)
        return image


class StableHordeImageProvider:
    """Community-powered Stable Horde adapter with bounded queue polling."""

    model_name = "worker-selected"
    api_base = "https://stablehorde.net/api/v2"

    @staticmethod
    def _download_result_image(image_url):
        allowed_suffixes = ("stablehorde.net", "r2.dev", "cloudflarestorage.com")
        current_url = image_url
        for _attempt in range(4):
            parsed = urlparse(current_url)
            hostname = (parsed.hostname or "").lower()
            allowed_host = any(
                hostname == suffix or hostname.endswith("." + suffix)
                for suffix in allowed_suffixes
            )
            if parsed.scheme != "https" or not allowed_host or parsed.port not in (None, 443):
                raise ValueError("Stable Horde returned an image URL outside the approved HTTPS hosts.")
            response = requests.get(
                current_url, timeout=REQUEST_TIMEOUT, allow_redirects=False, stream=True
            )
            if response.is_redirect:
                location = response.headers.get("Location")
                if not location:
                    raise ValueError("Stable Horde returned an invalid image redirect.")
                current_url = urljoin(current_url, location)
                continue
            response.raise_for_status()
            return _read_bounded_response(response)
        raise ValueError("Stable Horde returned too many image redirects.")

    def generate_image(self, prompt, *, model=None, usage_context=None):
        selected_model = model or self.model_name
        if selected_model != self.model_name:
            raise ValueError("Only the configured Stable Horde model is allowed.")
        api_key = getattr(settings, "STABLE_HORDE_API_KEY", "") or "0000000000"
        headers = {
            "apikey": api_key,
            "Client-Agent": "workbeam:1.0.0:github.com/aalphablackk/social-setup",
            "Content-Type": "application/json",
        }
        payload = {
            "prompt": prompt,
            "params": {
                "width": 768,
                "height": 960,
                "steps": 25,
                "n": 1,
                "sampler_name": "k_euler",
            },
            "r2": True,
        }
        submitted = requests.post(
            f"{self.api_base}/generate/async",
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        submitted.raise_for_status()
        job_id = submitted.json().get("id")
        if not job_id:
            raise ValueError("Stable Horde did not return a generation job ID.")

        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            status_response = requests.get(
                f"{self.api_base}/generate/check/{job_id}",
                headers=headers,
                timeout=(10, 30),
            )
            status_response.raise_for_status()
            status = status_response.json()
            if status.get("faulted"):
                raise ValueError("Stable Horde could not complete the image request.")
            if status.get("done"):
                break
            time.sleep(3)
        else:
            raise TimeoutError("Stable Horde is taking too long. Try again later.")

        result_response = requests.get(
            f"{self.api_base}/generate/status/{job_id}",
            headers=headers,
            timeout=(10, 45),
        )
        result_response.raise_for_status()
        generations = result_response.json().get("generations") or []
        generation = generations[0] if generations else {}
        image_url = generation.get("img")
        if not image_url:
            raise ValueError("Stable Horde completed without returning an image.")
        actual_model = str(generation.get("model") or selected_model)[:120]
        image_bytes = self._download_result_image(image_url)
        image = _validate_image(image_bytes)
        self.last_model_name = actual_model
        _record_image_usage("stable_horde", actual_model, "carousel_visuals", usage_context)
        return image



class AutoFreeImageProvider:
    """Try eligible hosted free image providers in priority order; never use paid APIs."""

    def __init__(self):
        self.last_provider_name = ""
        self.last_model_name = ""

    def generate_image(self, prompt, *, model=None, usage_context=None):
        # Import lazily to avoid a module cycle with the provider factory.
        from ai_providers.factory import (
            IMAGE_PROVIDERS, get_automatic_free_image_providers, get_image_model_name,
        )

        available = get_automatic_free_image_providers()
        failures = []
        for provider_name in available:
            if provider_name not in available:
                continue
            selected_model = get_image_model_name(provider_name)
            provider = IMAGE_PROVIDERS[provider_name]()
            try:
                image = provider.generate_image(
                    prompt, model=selected_model, usage_context=usage_context
                )
                self.last_provider_name = provider_name
                actual_model = getattr(provider, "last_model_name", None)
                self.last_model_name = (
                    actual_model if isinstance(actual_model, str) and actual_model
                    else selected_model
                )
                return image
            except Exception as exc:
                failures.append(f"{provider_name}:{type(exc).__name__}")
                logger.warning(
                    "Free image provider %s failed; trying the next eligible free provider (%s).",
                    provider_name,
                    type(exc).__name__,
                )
        if not failures:
            raise RuntimeError("No verified free image provider is currently enabled.")
        raise RuntimeError(
            "No eligible free image provider could complete this request. Check provider availability or choose a provider manually."
        )
