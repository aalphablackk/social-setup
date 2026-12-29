import io
import logging
import zipfile

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST
from PIL import Image

from ai_providers.factory import (
    get_available_image_providers, get_automatic_free_image_providers, get_image_model_name,
    get_user_provider_preference, resolve_image_provider_name,
)
from .models import CarouselSlideAsset, CarouselVisualJob, ContentDraft
from .views import _create_editable_copy
from .services.visuals import compose_carousel_slide

logger = logging.getLogger(__name__)


def _editable_draft(draft):
    if draft.status == ContentDraft.Status.APPROVED:
        return _create_editable_copy(draft)
    return draft


def _validate_visual_request(*, request, draft, provider_name, art_direction):
    if settings.VERCEL_DEPLOYMENT and not settings.CLOUDINARY_MEDIA_STORAGE_ENABLED:
        raise ValueError(
            "Carousel image storage is not configured for this deployment. Add Cloudinary media credentials before generating visuals."
        )
    resolve_image_provider_name(
        user=request.user,
        operation="carousel_visuals",
        provider_name=provider_name or None,
    )
    allowed_directions = {value for value, _label in CarouselVisualJob.ArtDirection.choices}
    if art_direction not in allowed_directions:
        raise ValueError("Choose a supported visual style.")
    active = CarouselVisualJob.objects.filter(
        draft=draft,
        status__in=[CarouselVisualJob.Status.QUEUED, CarouselVisualJob.Status.RUNNING],
    ).exists()
    if active:
        raise ValueError("A visual-generation job is already running for this draft.")


def _queue_visual_job(*, request, draft, slide_numbers, provider_name=None, art_direction=None):
    selected_provider = resolve_image_provider_name(
        user=request.user,
        operation="carousel_visuals",
        provider_name=provider_name or None,
    )
    model_name = get_image_model_name(selected_provider)
    from django.db import transaction
    from .tasks import enqueue_carousel_visual_job

    with transaction.atomic():
        locked_draft = ContentDraft.objects.select_for_update().get(pk=draft.pk)
        active = CarouselVisualJob.objects.filter(
            draft=locked_draft,
            status__in=[CarouselVisualJob.Status.QUEUED, CarouselVisualJob.Status.RUNNING],
        ).exists()
        if active:
            raise ValueError("A visual-generation job is already running for this draft.")
        job = CarouselVisualJob(
            owner=request.user,
            draft=locked_draft,
            provider_name=selected_provider,
            model_name=model_name,
            art_direction=art_direction,
            slide_numbers=slide_numbers,
            last_activity_at=timezone.now(),
        )
        job.full_clean()
        job.save()
        transaction.on_commit(
            lambda: _enqueue_visual_job(job.pk, enqueue_carousel_visual_job)
        )
    return job


def _enqueue_visual_job(job_id, enqueue):
    logger.info("Enqueueing carousel visual job %s.", job_id)
    try:
        enqueue(job_id)
    except Exception:
        logger.exception(
            "Could not enqueue carousel visual job %s. Recovery will retry it.",
            job_id,
        )


@login_required
@require_POST
def content_generate_visuals(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    slides = draft.package.get("carousel", [])
    if not slides:
        messages.error(request, "This content package does not contain a carousel.")
        return redirect("content:detail", pk=pk)
    raw_numbers = request.POST.getlist("slides")
    try:
        slide_numbers = sorted({int(value) for value in raw_numbers})
        if not slide_numbers:
            raise ValueError("Select at least one slide to generate.")
        if any(number < 1 or number > len(slides) for number in slide_numbers):
            raise ValueError("One or more selected slides are invalid.")
        selected_provider = request.POST.get("provider", "").strip()
        art_direction = request.POST.get("art_direction", "editorial")
        _validate_visual_request(
            request=request,
            draft=draft,
            provider_name=selected_provider,
            art_direction=art_direction,
        )
        draft = _editable_draft(draft)
        job = _queue_visual_job(
            request=request,
            draft=draft,
            slide_numbers=slide_numbers,
            provider_name=selected_provider,
            art_direction=art_direction,
        )
    except (ValueError, TypeError, ValidationError) as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)
    messages.info(
        request,
        f"Visual generation queued for {len(slide_numbers)} slide(s). You can keep editing while the worker runs.",
    )
    return redirect("content:detail", pk=draft.pk)


@login_required
@require_POST
def content_regenerate_visual(request, pk, slide_number):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    slides = draft.package.get("carousel", [])
    if slide_number < 1 or slide_number > len(slides):
        raise Http404
    try:
        selected_provider = request.POST.get("provider", "").strip()
        art_direction = request.POST.get("art_direction", "editorial")
        _validate_visual_request(
            request=request,
            draft=draft,
            provider_name=selected_provider,
            art_direction=art_direction,
        )
        draft = _editable_draft(draft)
        _queue_visual_job(
            request=request,
            draft=draft,
            slide_numbers=[slide_number],
            provider_name=selected_provider,
            art_direction=art_direction,
        )
    except (ValueError, ValidationError) as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)
    messages.info(request, f"Slide {slide_number} visual regeneration was queued.")
    return redirect("content:detail", pk=draft.pk)


@login_required
@require_POST
def content_remove_visual(request, pk, slide_number):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    draft = _editable_draft(draft)
    asset = get_object_or_404(
        CarouselSlideAsset,
        draft=draft,
        slide_number=slide_number,
    )
    asset.delete()
    messages.success(request, f"Slide {slide_number} visual removed.")
    return redirect("content:detail", pk=draft.pk)


@login_required
@require_POST
def content_replace_visual(request, pk, slide_number):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    slides = draft.package.get("carousel", [])
    if slide_number < 1 or slide_number > len(slides):
        raise Http404
    uploaded = request.FILES.get("image")
    if not uploaded:
        messages.error(request, "Choose an image file to upload.")
        return redirect("content:detail", pk=pk)
    if uploaded.size > 10 * 1024 * 1024:
        messages.error(request, "The replacement image must be 10 MB or smaller.")
        return redirect("content:detail", pk=pk)
    if settings.VERCEL_DEPLOYMENT and not settings.CLOUDINARY_MEDIA_STORAGE_ENABLED:
        messages.error(request, "Persistent image storage is not configured for this deployment.")
        return redirect("content:detail", pk=pk)
    try:
        with Image.open(uploaded) as image:
            image.verify()
        uploaded.seek(0)
        with Image.open(uploaded) as image:
            if image.format not in {"PNG", "JPEG", "WEBP"}:
                raise ValueError("Use a PNG, JPEG or WebP image.")
            if image.width * image.height > 25_000_000:
                raise ValueError("The uploaded image dimensions are too large.")
            normalized = io.BytesIO()
            image.convert("RGB").save(normalized, format="PNG", optimize=True)
            image_bytes = normalized.getvalue()
    except (OSError, ValueError) as exc:
        messages.error(request, str(exc) or "The uploaded file is not a valid image.")
        return redirect("content:detail", pk=pk)
    draft = _editable_draft(draft)
    slide = draft.package.get("carousel", [])[slide_number - 1]
    existing_art_direction = CarouselSlideAsset.objects.filter(
        draft=draft,
        slide_number=slide_number,
    ).values_list("art_direction", flat=True).first()
    art_direction = existing_art_direction or CarouselVisualJob.ArtDirection.EDITORIAL
    try:
        composed_bytes = compose_carousel_slide(
            image_bytes,
            draft=draft,
            slide=slide,
            slide_number=slide_number,
            slide_count=len(draft.package.get("carousel", [])),
            art_direction=art_direction,
        )
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=draft.pk)
    asset, _created = CarouselSlideAsset.objects.get_or_create(
        draft=draft,
        slide_number=slide_number,
        defaults={"status": CarouselSlideAsset.Status.READY},
    )
    old_name = asset.image.name if asset.image else ""
    old_background_name = asset.background_image.name if asset.background_image else ""
    new_name = ""
    new_background_name = ""
    try:
        asset.background_image.save(
            f"slide-{slide_number}-background.png",
            ContentFile(image_bytes),
            save=False,
        )
        new_background_name = asset.background_image.name
        asset.image.save(
            f"slide-{slide_number}.png",
            ContentFile(composed_bytes),
            save=False,
        )
        new_name = asset.image.name
        asset.status = CarouselSlideAsset.Status.READY
        asset.is_stale = False
        asset.error_message = ""
        asset.provider_name = "user_upload"
        asset.model_name = ""
        asset.width = 1080
        asset.height = 1350
        asset.job = None
        asset.save()
    except Exception:
        for stored_name, previous_name in (
            (new_name, old_name),
            (new_background_name, old_background_name),
        ):
            if stored_name and stored_name != previous_name:
                try:
                    asset.image.storage.delete(stored_name)
                except Exception:
                    logger.exception("Could not clean up failed replacement file %s.", stored_name)
        logger.exception(
            "Could not save uploaded carousel replacement for draft=%s slide=%s.",
            draft.pk,
            slide_number,
        )
        messages.error(request, "The replacement image could not be saved. Your previous artwork was kept.")
        return redirect("content:detail", pk=draft.pk)
    for stored_name, current_name in (
        (old_name, asset.image.name),
        (old_background_name, asset.background_image.name),
    ):
        if stored_name and stored_name != current_name:
            try:
                asset.image.storage.delete(stored_name)
            except Exception:
                logger.exception("Could not remove replaced carousel file %s.", stored_name)
    messages.success(request, f"Your replacement for slide {slide_number} was saved.")
    return redirect("content:detail", pk=draft.pk)


@login_required
@require_GET
def content_visual_studio(request, pk):
    """Dedicated, owner-scoped carousel artwork workspace."""
    draft = get_object_or_404(ContentDraft.objects.prefetch_related("carousel_assets", "visual_jobs"), pk=pk, owner=request.user)
    asset_map = {asset.slide_number: asset for asset in draft.carousel_assets.all()}
    slides = [{**slide, "slide_number": number, "asset": asset_map.get(number)} for number, slide in enumerate(draft.package.get("carousel", []), start=1)]
    available_image_providers = get_available_image_providers()
    preference = get_user_provider_preference(request.user)
    selected_image_provider = preference.image_operation_overrides.get(
        "carousel_visuals", preference.default_image_provider
    )
    provider_choices = list(available_image_providers.items())
    if (
        bool(get_automatic_free_image_providers())
        or selected_image_provider == "auto_free"
    ):
        provider_choices.insert(0, ("auto_free", "Automatic (free providers only)"))
    return render(request, "content/visual_studio.html", {
        "draft": draft,
        "slides": slides,
        "visual_jobs": draft.visual_jobs.all()[:5],
        "art_direction_choices": CarouselVisualJob.ArtDirection.choices,
        "provider_choices": provider_choices,
        "selected_image_provider": selected_image_provider,
        "has_visual_assets": draft.carousel_assets.filter(is_stale=False).exclude(image="").exists(),
    })


@login_required
@require_POST
def content_recompose_visuals(request, pk):
    """Reapply the current typography/layout to saved backgrounds without another AI call."""
    draft = get_object_or_404(ContentDraft.objects.prefetch_related("carousel_assets"), pk=pk, owner=request.user)
    draft = _editable_draft(draft)
    slides = draft.package.get("carousel", [])
    assets = list(draft.carousel_assets.filter(is_stale=False).exclude(background_image=""))
    if not assets:
        messages.error(request, "There are no saved background images to recompose yet.")
        return redirect("content:visual_studio", pk=draft.pk)

    refreshed = 0
    failures = []
    for asset in assets:
        if asset.slide_number < 1 or asset.slide_number > len(slides):
            failures.append(asset.slide_number)
            continue
        try:
            asset.background_image.open("rb")
            try:
                background = asset.background_image.read()
            finally:
                asset.background_image.close()
            rendered = compose_carousel_slide(
                background,
                draft=draft,
                slide=slides[asset.slide_number - 1],
                slide_number=asset.slide_number,
                slide_count=len(slides),
                art_direction=asset.art_direction,
            )
            old_name = asset.image.name if asset.image else ""
            asset.image.save(
                f"slide-{asset.slide_number:02d}-composed.png",
                ContentFile(rendered),
                save=False,
            )
            asset.status = CarouselSlideAsset.Status.READY
            asset.is_stale = False
            asset.error_message = ""
            asset.width, asset.height = 1080, 1350
            asset.save()
            if old_name and old_name != asset.image.name:
                asset.image.storage.delete(old_name)
            refreshed += 1
        except Exception:
            logger.exception("Could not recompose visual for draft=%s slide=%s", draft.pk, asset.slide_number)
            failures.append(asset.slide_number)

    if refreshed:
        messages.success(request, f"Updated the typography and layout on {refreshed} saved slide(s). No image-generation credits were used.")
    if failures:
        messages.warning(request, "Could not refresh slide(s): " + ", ".join(str(number) for number in failures))
    return redirect("content:visual_studio", pk=draft.pk)


@login_required
@require_GET
def content_download_visual(request, pk, slide_number):
    """Download one final, composed carousel slide."""
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    asset = get_object_or_404(CarouselSlideAsset, draft=draft, slide_number=slide_number, is_stale=False)
    if not asset.image:
        raise Http404("No downloadable artwork exists for this slide.")
    try:
        asset.image.open("rb")
    except FileNotFoundError as exc:
        raise Http404("This slide file is missing. Regenerate or replace its artwork.") from exc
    try:
        payload = asset.image.read()
        extension = asset.image.name.rsplit(".", 1)[-1].lower()
        content_type = "image/jpeg" if extension in {"jpg", "jpeg"} else "image/png"
        response = HttpResponse(payload, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{slugify(draft.title) or "carousel"}-slide-{slide_number:02d}.{extension}"'
        response["Cache-Control"] = "private, no-store"
        response["Content-Length"] = len(payload)
        return response
    finally:
        asset.image.close()


@login_required
@require_GET
def content_visual_job_poll(request, pk):
    job = get_object_or_404(CarouselVisualJob, pk=pk, owner=request.user)
    response = JsonResponse({
        "status": job.status,
        "message": job.error_message or job.get_status_display(),
        "terminal": job.status in (
            CarouselVisualJob.Status.COMPLETED,
            CarouselVisualJob.Status.PARTIAL,
            CarouselVisualJob.Status.FAILED,
        ),
    })
    response["Cache-Control"] = "no-store"
    return response


@login_required
@require_GET
def content_export_visuals(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    assets = list(
        draft.carousel_assets.filter(is_stale=False).exclude(image="")
        .order_by("slide_number")
    )
    if not assets:
        messages.error(request, "Generate or upload at least one slide visual before exporting.")
        return redirect("content:detail", pk=pk)
    output = io.BytesIO()
    skipped = []
    exported = 0
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for asset in assets:
            try:
                asset.image.open("rb")
                try:
                    payload = asset.image.read()
                finally:
                    asset.image.close()
            except FileNotFoundError:
                skipped.append(asset.slide_number)
                continue
            extension = asset.image.name.rsplit(".", 1)[-1]
            archive.writestr(f"slide-{asset.slide_number:02d}.{extension}", payload)
            exported += 1
        if exported and skipped:
            archive.writestr(
                "missing-slides.txt",
                "These slide files were missing from storage. Regenerate or replace them: "
                + ", ".join(map(str, skipped)) + "\n",
            )
    if not exported:
        messages.error(request, "The slide files are missing. Regenerate or replace artwork before exporting.")
        return redirect("content:detail", pk=pk)
    filename = slugify(draft.title) or f"content-{draft.pk}"
    response = HttpResponse(output.getvalue(), content_type="application/zip")
    response["Cache-Control"] = "private, no-store"
    response["Content-Disposition"] = f'attachment; filename="{filename}-carousel.zip"'
    return response
