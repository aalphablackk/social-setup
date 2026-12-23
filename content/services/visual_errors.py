"""Map image failures to actionable, safe messages without exposing credentials."""

from ai_providers.image_services import ImageProviderCooldown


def visual_failure_message(exc, *, storage=False):
    if storage:
        return "Image generated, but saving it failed. Check local media permissions or Cloudinary configuration."
    seen = set()
    current = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, ImageProviderCooldown):
            return "Waiting for the provider's next free request slot."
        status = getattr(current, "status_code", None) or getattr(current, "code", None)
        if status is None:
            status = getattr(getattr(current, "response", None), "status_code", None)
        try:
            status = int(status)
        except (TypeError, ValueError):
            status = None
        if status == 429:
            return "The image provider rate limit or quota was reached (429). Wait or choose another enabled provider."
        if status in (401, 403):
            return "The image provider rejected access. Check the API key, account permissions and image-model access."
        if status == 404:
            return "The image model or endpoint was not found. Check the selected model and provider configuration."
        if status in (400, 422):
            return "The image provider rejected the request. Check model availability and supported image settings."
        if status in (408, 425, 500, 502, 503, 504):
            return "The image provider is temporarily unavailable. Retry after a short wait."
        message = str(current).lower()
        if "daily image quota" in message or "daily image budget" in message:
            return "The configured free image quota is exhausted or too small. Wait for reset or choose another enabled provider."
        if "not configured" in message or "not enabled" in message or "no verified free image provider" in message:
            return "Image provider configuration is incomplete. Check server settings and enabled providers."
        if "no eligible free image provider" in message:
            return "All eligible free image providers failed. Check their configuration or try one enabled provider individually."
        if "slide text is too long" in message:
            return "Slide copy does not fit the export. Shorten the heading or supporting copy, then retry."
        if any(word in message for word in ("unreadable image", "invalid image payload", "did not return an image", "without returning an image", "oversized image", "empty or oversized image")):
            return "The provider did not return a usable image. Retry or select another enabled image provider."
        if "prompt exceeds" in message:
            return "The image request is too long for this provider. Shorten the visual direction and retry."
        if isinstance(current, (TimeoutError, ConnectionError)) or any(
            word in type(current).__name__.lower() for word in ("timeout", "connection")
        ):
            return "The image request timed out or could not connect. Check the connection and retry."
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    return "This slide could not be generated. Check the worker log for the cause and retry only this slide."
