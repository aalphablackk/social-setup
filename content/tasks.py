import logging
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from huey import RetryTask, crontab

from research.queue import huey
from research.models import ResearchFinding
from brands.models import Brand
from .models import (
    ContentDraft, ContentDraftResearchSource, ContentGenerationJob,
    CarouselVisualJob, CarouselSlideAsset,
)
from .services.generation import ContentGenerationError, generate_content_package
from .services.visuals import PROMPT_VERSION, generate_composed_slide
from .services.visual_errors import visual_failure_message
from ai_providers.image_services import ImageProviderCooldown

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
STALE_AFTER = timedelta(minutes=45)


def _retryable(exc):
    current = exc
    seen = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        status = getattr(current, "status_code", None) or getattr(current, "code", None)
        if status is None:
            status = getattr(getattr(current, "response", None), "status_code", None)
        try:
            if int(status) in (408, 425, 429, 500, 502, 503, 504):
                return True
        except (TypeError, ValueError):
            pass
        if isinstance(current, (TimeoutError, ConnectionError)):
            return True
        name = type(current).__name__.lower()
        if any(word in name for word in ("timeout", "connection", "ratelimit", "servererror")):
            return True
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    return False


@huey.task()
def execute_content_generation(job_id):
    now = timezone.now()
    with transaction.atomic():
        job = ContentGenerationJob.objects.select_for_update().filter(pk=job_id).first()
        if not job or job.status in (ContentGenerationJob.Status.COMPLETED, ContentGenerationJob.Status.FAILED):
            return job_id
        if job.status == ContentGenerationJob.Status.RUNNING:
            return job_id
        job.status = ContentGenerationJob.Status.RUNNING
        job.attempt_count += 1
        job.started_at = job.started_at or now
        job.last_activity_at = now
        job.error_message = ""
        job.save(update_fields=["status", "attempt_count", "started_at", "last_activity_at", "error_message"])
        owner_id = job.owner_id
        payload = dict(job.payload)

    try:
        brand = Brand.objects.filter(pk=payload.get("brand_id"), created_by_id=owner_id, is_active=True).first() if payload.get("brand_id") else None
        finding = ResearchFinding.objects.filter(pk=payload.get("finding_id"), session__created_by_id=owner_id, session__status="completed").select_related("session").first() if payload.get("finding_id") else None
        if payload.get("brand_id") and not brand:
            raise ContentGenerationError("The selected brand is no longer available. Please create a new request.")
        if payload.get("finding_id") and not finding:
            raise ContentGenerationError("The selected research finding is no longer available. Please create a new request.")

        brief = payload["brief"]
        result = generate_content_package(
            user=job.owner,
            brief=brief,
            brand=brand,
            finding=finding,
            provider_name=job.provider_name or None,
            model_name=job.model_name or None,
            operation="content_package",
            usage_context={
                "user_id": job.owner_id,
                "brand_id": payload.get("brand_id"),
                "content_generation_job_id": job.pk,
            },
        )
        selected = result["ideas"][0]
        with transaction.atomic():
            draft = ContentDraft(
                owner=job.owner, brand=brand, title=selected["title"], topic=brief["topic"],
                brief=brief.get("brief", ""), objective=brief["objective"], platform=brief["platform"],
                content_format=brief["content_format"], tone=brief.get("tone", ""),
                audience=brief.get("audience") or (brand.target_audience if brand else ""),
                recognition_goal=brief.get("recognition_goal", ""), selected_angle=selected,
                package={**result["package"], "ideas": result["ideas"]},
                ai_provider=job.provider_name,
                ai_model=job.model_name,
            )
            draft.full_clean()
            draft.save()
            if finding:
                ContentDraftResearchSource.objects.create(draft=draft, finding=finding)
            ContentGenerationJob.objects.filter(pk=job_id).update(
                status=ContentGenerationJob.Status.COMPLETED, draft=draft,
                completed_at=timezone.now(), last_activity_at=timezone.now(), error_message="",
            )
        return draft.pk
    except Exception as exc:
        job = ContentGenerationJob.objects.get(pk=job_id)
        if _retryable(exc) and job.attempt_count < MAX_ATTEMPTS:
            ContentGenerationJob.objects.filter(pk=job_id).update(
                status=ContentGenerationJob.Status.QUEUED,
                last_activity_at=timezone.now(),
                error_message="A temporary provider issue occurred. Workbeam will retry shortly.",
            )
            logger.warning("Content generation job %s will retry (attempt %s/%s).", job_id, job.attempt_count, MAX_ATTEMPTS)
            raise RetryTask(delay=30 * job.attempt_count)
        logger.exception("Content generation job %s failed.", job_id)
        message = str(exc) if isinstance(exc, ContentGenerationError) else "Workbeam could not create this content. Please try again."
        ContentGenerationJob.objects.filter(pk=job_id).update(
            status=ContentGenerationJob.Status.FAILED,
            error_message=message[:500],
            completed_at=timezone.now(),
            last_activity_at=timezone.now(),
        )
        return None


def enqueue_content_generation(job_id):
    result = execute_content_generation(job_id)
    ContentGenerationJob.objects.filter(pk=job_id).update(task_id=result.id)
    return result


@huey.periodic_task(crontab(minute="*/5"))
def recover_stale_content_jobs():
    cutoff = timezone.now() - STALE_AFTER
    ids = list(ContentGenerationJob.objects.filter(
        status__in=[ContentGenerationJob.Status.QUEUED, ContentGenerationJob.Status.RUNNING],
        last_activity_at__lt=cutoff,
    ).values_list("pk", flat=True))
    recovered = 0
    for job_id in ids:
        with transaction.atomic():
            job = ContentGenerationJob.objects.select_for_update().filter(pk=job_id).first()
            if not job or job.status not in (ContentGenerationJob.Status.QUEUED, ContentGenerationJob.Status.RUNNING):
                continue
            if job.attempt_count >= MAX_ATTEMPTS:
                job.status = ContentGenerationJob.Status.FAILED
                job.error_message = "Content generation stopped unexpectedly. Please submit a new request."
                job.completed_at = timezone.now()
                job.last_activity_at = timezone.now()
                job.save(update_fields=["status", "error_message", "completed_at", "last_activity_at"])
                continue
            job.status = ContentGenerationJob.Status.QUEUED
            job.error_message = ""
            job.last_activity_at = timezone.now()
            job.save(update_fields=["status", "error_message", "last_activity_at"])
            transaction.on_commit(lambda queued_id=job.pk: enqueue_content_generation(queued_id))
            recovered += 1
    if recovered:
        logger.info("Re-enqueued %s stale content generation job(s).", recovered)
    return recovered



@huey.task()
def execute_carousel_visual_job(job_id):
    now = timezone.now()
    with transaction.atomic():
        job = CarouselVisualJob.objects.select_for_update().select_related("draft", "owner").filter(pk=job_id).first()
        if not job or job.status in (
            CarouselVisualJob.Status.COMPLETED,
            CarouselVisualJob.Status.PARTIAL,
            CarouselVisualJob.Status.FAILED,
        ):
            return job_id
        if job.status == CarouselVisualJob.Status.RUNNING:
            return job_id
        job.status = CarouselVisualJob.Status.RUNNING
        job.attempt_count += 1
        job.started_at = job.started_at or now
        job.last_activity_at = now
        job.error_message = ""
        job.save(update_fields=[
            "status", "attempt_count", "started_at", "last_activity_at", "error_message",
        ])
        attempt_count = job.attempt_count
        draft = job.draft
        slide_numbers = list(job.slide_numbers)
        provider_name = job.provider_name
        model_name = job.model_name
        art_direction = job.art_direction

    slides = draft.package.get("carousel", [])
    transient_failure = False
    ready_this_attempt = False
    for slide_number in slide_numbers:
        slide = slides[slide_number - 1]
        asset, _created = CarouselSlideAsset.objects.get_or_create(
            draft=draft,
            slide_number=slide_number,
            defaults={
                "job": job,
                "status": CarouselSlideAsset.Status.FAILED,
                "error_message": "Waiting for image generation.",
            },
        )
        if (
            asset.job_id == job.pk
            and asset.status == CarouselSlideAsset.Status.READY
            and asset.image
        ):
            continue
        old_image_name = asset.image.name if asset.image else ""
        old_background_name = asset.background_image.name if asset.background_image else ""
        new_image_name = ""
        new_background_name = ""
        saving_image = False
        try:
            (
                background, rendered, prompt_hash,
                actual_provider_name, actual_model_name,
            ) = generate_composed_slide(
                draft=draft,
                slide=slide,
                slide_number=slide_number,
                slide_count=len(slides),
                provider_name=provider_name,
                model_name=model_name,
                art_direction=art_direction,
                usage_context={
                    "user_id": job.owner_id,
                    "brand_id": draft.brand_id,
                    "content_draft_id": draft.pk,
                    "carousel_visual_job_id": job.pk,
                },
            )
            saving_image = True
            asset.job = job
            asset.provider_name = actual_provider_name
            asset.model_name = actual_model_name
            asset.art_direction = art_direction
            asset.prompt_version = PROMPT_VERSION
            asset.prompt_hash = prompt_hash
            asset.width = 1080
            asset.height = 1350
            asset.status = CarouselSlideAsset.Status.READY
            asset.is_stale = False
            asset.error_message = ""
            asset.background_image.save(
                f"slide-{slide_number}-background.png",
                ContentFile(background),
                save=False,
            )
            new_background_name = asset.background_image.name
            asset.image.save(
                f"slide-{slide_number}.png",
                ContentFile(rendered),
                save=False,
            )
            new_image_name = asset.image.name
            asset.save()
        except Exception as exc:
            for new_name, old_name in (
                (new_image_name, old_image_name), (new_background_name, old_background_name),
            ):
                if new_name and new_name != old_name:
                    try:
                        default_storage.delete(new_name)
                    except Exception:
                        logger.exception("Could not clean up failed visual write for job=%s.", job.pk)
            logger.exception(
                "Carousel visual generation failed for job=%s slide=%s.",
                job.pk,
                slide_number,
            )
            asset.job = job
            asset.provider_name = provider_name
            asset.model_name = model_name
            asset.art_direction = art_direction
            asset.status = CarouselSlideAsset.Status.FAILED
            asset.error_message = visual_failure_message(exc, storage=saving_image)
            asset.save(update_fields=[
                "job", "provider_name", "model_name", "art_direction", "status",
                "is_stale", "error_message", "updated_at",
            ])
            if isinstance(exc, ImageProviderCooldown) and provider_name == "pollinations":
                # No provider call was made. Resume unfinished slides after the cooldown.
                if ready_this_attempt or attempt_count < MAX_ATTEMPTS:
                    CarouselVisualJob.objects.filter(pk=job_id).update(
                        status=CarouselVisualJob.Status.QUEUED,
                        attempt_count=0 if ready_this_attempt else attempt_count,
                        last_activity_at=timezone.now(),
                        error_message="Waiting for the next free image request slot. Completed slides are saved.",
                    )
                    raise RetryTask(delay=exc.retry_after + 1)
                asset.error_message = "The free request slot remained busy. Retry later or select another enabled provider."
                asset.save(update_fields=["error_message", "updated_at"])
                break
            transient_failure = transient_failure or _retryable(exc)
        else:
            ready_this_attempt = True
            for old_name in (old_image_name, old_background_name):
                if not old_name:
                    continue
                if old_name in (asset.image.name, asset.background_image.name):
                    continue
                try:
                    default_storage.delete(old_name)
                except Exception:
                    logger.exception(
                        "Could not remove replaced carousel file %s for asset=%s.",
                        old_name,
                        asset.pk,
                    )

    if transient_failure and attempt_count < MAX_ATTEMPTS:
        CarouselVisualJob.objects.filter(pk=job_id).update(
            status=CarouselVisualJob.Status.QUEUED,
            last_activity_at=timezone.now(),
            error_message="A temporary image-provider issue occurred. Workbeam will retry.",
        )
        raise RetryTask(delay=30 * attempt_count)

    ready_count = CarouselSlideAsset.objects.filter(
        job=job,
        status=CarouselSlideAsset.Status.READY,
        is_stale=False,
        image__gt="",
    ).count()
    if ready_count == len(slide_numbers):
        final_status = CarouselVisualJob.Status.COMPLETED
        error_message = ""
    elif ready_count:
        final_status = CarouselVisualJob.Status.PARTIAL
        error_message = f"{len(slide_numbers) - ready_count} slide visual(s) need another attempt."
    else:
        final_status = CarouselVisualJob.Status.FAILED
        reasons = list(CarouselSlideAsset.objects.filter(
            job=job, status=CarouselSlideAsset.Status.FAILED,
        ).order_by().values_list("error_message", flat=True).distinct()[:2])
        error_message = (
            reasons[0] if len(reasons) == 1 and reasons[0]
            else "No slide visuals were generated. Review the individual slide errors and retry."
        )
    CarouselVisualJob.objects.filter(pk=job_id).update(
        status=final_status,
        error_message=error_message,
        completed_at=timezone.now(),
        last_activity_at=timezone.now(),
    )
    return job_id


def enqueue_carousel_visual_job(job_id):
    result = execute_carousel_visual_job(job_id)
    CarouselVisualJob.objects.filter(pk=job_id).update(task_id=result.id)
    return result


@huey.periodic_task(crontab(minute="*/5"))
def recover_stale_carousel_visual_jobs():
    cutoff = timezone.now() - STALE_AFTER
    ids = list(CarouselVisualJob.objects.filter(
        status__in=[CarouselVisualJob.Status.QUEUED, CarouselVisualJob.Status.RUNNING],
        last_activity_at__lt=cutoff,
    ).values_list("pk", flat=True))
    recovered = 0
    for job_id in ids:
        with transaction.atomic():
            job = CarouselVisualJob.objects.select_for_update().filter(pk=job_id).first()
            if not job or job.status not in (
                CarouselVisualJob.Status.QUEUED,
                CarouselVisualJob.Status.RUNNING,
            ):
                continue
            if job.attempt_count >= MAX_ATTEMPTS:
                ready_count = job.assets.filter(
                    status=CarouselSlideAsset.Status.READY,
                    is_stale=False,
                    image__gt="",
                ).count()
                job.status = (
                    CarouselVisualJob.Status.PARTIAL
                    if ready_count else CarouselVisualJob.Status.FAILED
                )
                job.error_message = "Visual generation stopped unexpectedly. Retry any failed slides."
                job.completed_at = timezone.now()
                job.last_activity_at = timezone.now()
                job.save(update_fields=[
                    "status", "error_message", "completed_at", "last_activity_at",
                ])
                continue
            job.status = CarouselVisualJob.Status.QUEUED
            job.error_message = ""
            job.last_activity_at = timezone.now()
            job.save(update_fields=["status", "error_message", "last_activity_at"])
            transaction.on_commit(
                lambda queued_id=job.pk: enqueue_carousel_visual_job(queued_id)
            )
            recovered += 1
    if recovered:
        logger.info("Re-enqueued %s stale carousel visual job(s).", recovered)
    return recovered
