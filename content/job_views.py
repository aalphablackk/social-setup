from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from ai_providers.factory import get_provider_model_name
from brands.models import Brand

from .forms import ContentBriefForm
from .models import ContentGenerationJob


@login_required
def content_create(request):
    initial = {}
    if request.method == "GET":
        requested_brand = request.GET.get("brand")
        if requested_brand:
            brands = Brand.objects.filter(created_by=request.user, is_active=True)
            chosen_brand = next(
                (brand for brand in brands if str(brand.pk) == requested_brand), None,
            )
            if chosen_brand:
                initial["brand"] = str(chosen_brand.pk)
    form = ContentBriefForm(request.POST if request.method == "POST" else None,
                            initial=initial, user=request.user)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        brand = data["brand"]
        finding = data["research_finding"]
        topic = data["topic"].strip()
        if not topic and not data["direction"].strip() and not finding:
            form.add_error("topic", "Enter a topic, a direction, or select a research finding.")
        else:
            if not topic and finding:
                topic = finding.topic or finding.finding[:180]
            brief = {
                "topic": topic or data["direction"].strip(),
                "direction": data["direction"].strip(),
                "brief": data["brief"],
                "objective": data["objective"],
                "platform": data["platform"],
                "content_format": data["content_format"],
                "tone": data["tone"],
                "audience": data["audience"],
                "recognition_goal": data["recognition_goal"],
            }
            now = timezone.now()
            with transaction.atomic():
                job = ContentGenerationJob.objects.create(
                    owner=request.user,
                    provider_name=data["provider"],
                    model_name=get_provider_model_name(data["provider"]),
                    payload={
                        "brief": brief,
                        "brand_id": brand.pk if brand else None,
                        "finding_id": finding.pk if finding else None,
                    },
                    last_activity_at=now,
                )
                transaction.on_commit(lambda job_id=job.pk: _enqueue(job_id))
            messages.info(request, "Your request is queued. You can leave this page and return to it later.")
            return redirect("content:generation_status", pk=job.pk)
    return render(request, "content/create.html", {
        "form": form,
        "has_available_providers": bool(form.fields["provider"].choices),
    })


def _enqueue(job_id):
    from .tasks import enqueue_content_generation
    try:
        enqueue_content_generation(job_id)
    except Exception:
        # The periodic recovery task will re-enqueue a persisted queued job.
        import logging
        logging.getLogger(__name__).exception("Could not enqueue content generation job %s.", job_id)


@login_required
def content_generation_status(request, pk):
    job = get_object_or_404(ContentGenerationJob, pk=pk, owner=request.user)
    return render(request, "content/generation_status.html", {"job": job})


@login_required
@require_GET
def content_generation_poll(request, pk):
    job = get_object_or_404(ContentGenerationJob, pk=pk, owner=request.user)
    if job.status == ContentGenerationJob.Status.COMPLETED and job.draft_id:
        message = "Your content is ready."
    elif job.status == ContentGenerationJob.Status.FAILED:
        message = job.error_message or "Content generation failed. Please try again."
    elif job.status == ContentGenerationJob.Status.RUNNING:
        message = "Workbeam is generating your content package."
    else:
        message = "Your request is waiting for the content worker."
    response = JsonResponse({
        "status": job.status,
        "message": message,
        "redirect_url": (
            redirect("content:detail", pk=job.draft_id).url
            if job.status == ContentGenerationJob.Status.COMPLETED and job.draft_id
            else None
        ),
    })
    response["Cache-Control"] = "no-store"
    return response
