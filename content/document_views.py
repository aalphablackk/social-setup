import logging
from importlib import import_module
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_GET

from .models import ContentDraft

logger = logging.getLogger(__name__)


class DocumentExportUnavailable(Exception):
    """The Word export dependency could not be loaded."""


def load_document_class():
    """Keep Word export dependencies out of Django's URL imports."""
    try:
        return import_module("docx").Document
    except (ImportError, AttributeError) as exc:
        raise DocumentExportUnavailable from exc


def build_content_document(draft):
    """Export saved copy only; no provider calls or storage writes."""
    def clean(value):
        return "".join(c for c in value if c in "\t\n\r" or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF)

    document_class = load_document_class()
    document = document_class()
    document.add_heading(clean(draft.title), 0)
    document.add_paragraph(clean(f"{draft.get_status_display()} | {draft.platform} | {draft.topic}"))
    if draft.brand_id:
        document.add_paragraph(clean(f"Brand: {draft.brand.name}"))
    document.add_paragraph("Review copy and verify claims before publishing.")
    package = draft.package if isinstance(draft.package, dict) else {}

    def paragraph(label, value):
        if isinstance(value, str) and value.strip():
            # XML 1.0 excludes control characters sometimes present in AI output.
            value = clean(value)
            document.add_heading(label, level=2)
            document.add_paragraph(value)

    paragraph("Opening hook", package.get("hook"))
    paragraph("Caption", package.get("caption"))
    paragraph("Call to action", package.get("cta"))
    slides = package.get("carousel")
    if isinstance(slides, list) and slides:
        document.add_heading("Carousel copy", level=1)
        for number, slide in enumerate(slides, 1):
            if isinstance(slide, dict):
                paragraph(f"Slide {number}", slide.get("heading"))
                paragraph("Supporting copy", slide.get("body"))
                paragraph("Visual direction", slide.get("visual_direction"))
    script = package.get("talking_head")
    if isinstance(script, dict):
        document.add_heading("Face-to-camera script", level=1)
        for field in ("spoken_hook", "script", "closing", "delivery_notes"):
            paragraph(field.replace("_", " ").title(), script.get(field))
        for field in ("beats", "on_screen_text"):
            if isinstance(script.get(field), list):
                paragraph(field.replace("_", " ").title(), "\n".join(x for x in script[field] if isinstance(x, str)))
    groups = package.get("hashtags")
    if isinstance(groups, list):
        for group in groups:
            if isinstance(group, dict) and isinstance(group.get("tags"), list):
                paragraph("Suggested hashtags (not verified trends)", " ".join(x for x in group["tags"] if isinstance(x, str)))
    paragraph("Presentation guidance", package.get("presentation"))
    paragraph("Evidence notes", package.get("claim_notes"))
    sources = draft.research_sources.filter(
        finding__session__created_by_id=draft.owner_id,
        finding__session__brand_id=draft.brand_id,
    ).select_related("finding").prefetch_related("finding__supporting_items")
    if sources:
        document.add_heading("Research references", level=1)
        for source in sources:
            paragraph("Finding", source.finding.finding)
            for item in source.finding.supporting_items.all():
                paragraph("Source", item.url)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


@login_required
@require_GET
def content_download_document(request, pk):
    draft = get_object_or_404(ContentDraft.objects.select_related("brand"), pk=pk, owner=request.user)
    try:
        document_bytes = build_content_document(draft)
    except DocumentExportUnavailable:
        logger.warning("Word export unavailable: install the pinned python-docx dependency.")
        response = HttpResponse(
            "Word export is temporarily unavailable. Your saved content is unchanged. "
            "Please contact the administrator and try again later.",
            status=503,
            content_type="text/plain; charset=utf-8",
        )
        response["Cache-Control"] = "private, no-store"
        return response
    response = HttpResponse(
        document_bytes,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    response["Content-Disposition"] = f'attachment; filename="{slugify(draft.title)[:80] or "content"}-{draft.pk}.docx"'
    response["Cache-Control"] = "private, no-store"
    return response
