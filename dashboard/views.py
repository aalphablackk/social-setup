def landing(request):
    """Render the public Workbeam introduction and product tour."""
    if request.user.is_authenticated:
        primary_url = reverse("home")
        primary_label = "Go to your workspace"
    else:
        primary_url = reverse("accounts:register")
        primary_label = "Get started"

    return render(
        request,
        "landing.html",
        {
            "primary_url": primary_url,
            "primary_label": primary_label,
            "login_url": reverse("accounts:login"),
            "brand_url": reverse("brands:list") if request.user.is_authenticated else reverse("accounts:register"),
            "research_url": reverse("research:home") if request.user.is_authenticated else reverse("accounts:register"),
            "is_authenticated": request.user.is_authenticated,
        },
    )


from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import reverse

from brands.models import Brand, BrandKnowledge
from research.models import ResearchSession
from content.models import ContentDraft, ContentGenerationJob, CarouselVisualJob, CarouselSlideAsset


@login_required
def home(request):
    display_name = request.user.first_name.strip() or request.user.get_username()
    brands = list(Brand.objects.filter(created_by=request.user, is_active=True))
    selected_brand_id = request.GET.get("brand")
    brand = next(
        (item for item in brands if str(item.pk) == selected_brand_id),
        brands[0] if brands else None,
    )
    if selected_brand_id == "independent":
        brand = None
    brand_id = brand.pk if brand else None
    scope_id = str(brand_id) if brand else "independent"
    query = "?" + urlencode({"brand": brand_id}) if brand else ""
    new_research_url = reverse("research:create") + query
    new_content_url = reverse("content:create") + query

    brand_exists = brand is not None
    knowledge_count = (
        BrandKnowledge.objects.filter(brand=brand, is_active=True).count()
        if brand_exists else 0
    )
    brand_brain_complete = knowledge_count > 0
    research_sessions = ResearchSession.objects.filter(
        created_by=request.user, brand=brand,
    )
    completed_research = research_sessions.filter(
        status=ResearchSession.Status.COMPLETED,
    ).first()
    latest_research = research_sessions.first()
    research_complete = completed_research is not None

    latest_draft = ContentDraft.objects.filter(
        owner=request.user, brand=brand,
    ).exclude(status=ContentDraft.Status.ARCHIVED).first()
    latest_job = ContentGenerationJob.objects.filter(
        owner=request.user, payload__brand_id=brand_id,
    ).first()
    # A completed job can point to a deleted or archived draft. A pending or
    # failed job is independently resumable; opening it never queues it again.
    resumable_job = (
        latest_job if latest_job and
        latest_job.status != ContentGenerationJob.Status.COMPLETED else None
    )

    preparation_steps = [
        {
            "key": "brand",
            "number": 1,
            "title": "Set up your brand",
            "description": "Optional: add your identity, industry, goals and platforms, or work independently.",
            "complete": brand_exists,
            "url": (
                reverse("brands:update", args=[brand.pk])
                if brand_exists else reverse("brands:create")
            ),
            "cta": "Review brand profile" if brand_exists else "Set up brand",
        },
        {
            "key": "brain",
            "number": 2,
            "title": "Build your Brand Brain",
            "description": "Optional: give Workbeam useful context about your story, audience, offers and voice.",
            "complete": brand_brain_complete,
            "url": (
                reverse("brands:knowledge", args=[brand.pk])
                if brand_exists else reverse("brands:create")
            ),
            "cta": "Manage Brand Brain" if brand_exists else "Create a brand first",
        },
        {
            "key": "research",
            "number": 3,
            "title": "Research your audience and niche",
            "description": "Optional for ordinary content: explore audience needs, trends and evidence-backed opportunities.",
            "complete": research_complete,
            "url": (
                reverse("research:detail", args=[latest_research.pk])
                if latest_research else new_research_url
            ),
            "cta": "Resume research" if latest_research else "Start research",
        },
    ]

    next_step = next(
        (step for step in preparation_steps if not step["complete"]),
        None,
    )
    completed_steps = sum(step["complete"] for step in preparation_steps)

    content_url = new_content_url
    content_cta = "Create content"
    if resumable_job:
        content_url = reverse("content:generation_status", args=[resumable_job.pk])
        if resumable_job.status == ContentGenerationJob.Status.FAILED:
            content_cta = "Review failed request"
        else:
            content_cta = "Resume generation"
    elif latest_draft:
        content_url = reverse("content:detail", args=[latest_draft.pk])
        content_cta = "Review content"

    content_step = {
        "key": "content",
        "number": 4,
        "title": "Create content",
        "description": "Turn your ideas, brand context and research into distinctive content packages, including hooks, carousels, captions and calls to action.",
        "complete": latest_draft is not None,
        "available": True,
        "url": content_url,
        "cta": content_cta,
    }

    # Inspect records without expensive remote storage requests on the dashboard.
    # ZIP/download endpoints remain the authoritative file-availability check.
    visual_summary = None
    if latest_draft:
        slides = latest_draft.package.get("carousel", [])
        slide_count = len(slides)
        recorded_ready = latest_draft.carousel_assets.filter(
            slide_number__gte=1, slide_number__lte=slide_count,
            status=CarouselSlideAsset.Status.READY, is_stale=False,
        ).exclude(image="").count()
        visual_job = latest_draft.visual_jobs.filter(owner=request.user).first()
        current_visuals = bool(slide_count and recorded_ready == slide_count)
        visual_summary = {
            "slide_count": slide_count,
            "recorded_ready": recorded_ready,
            "current_visuals": current_visuals,
            "job_status": visual_job.get_status_display() if visual_job else "",
            "job_running": bool(visual_job and visual_job.status in [
                CarouselVisualJob.Status.QUEUED, CarouselVisualJob.Status.RUNNING,
            ]),
            "visual_url": reverse("content:visual_studio", args=[latest_draft.pk]),
            "document_url": reverse("content:download_document", args=[latest_draft.pk]),
            "draft_url": reverse("content:detail", args=[latest_draft.pk]),
        }

    context = {
        "display_name": display_name,
        "onboarding_steps": preparation_steps,
        "content_step": content_step,
        "completed_steps": completed_steps,
        "total_preparation_steps": len(preparation_steps),
        "progress_percent": round(
            completed_steps / len(preparation_steps) * 100
        ),
        "next_step": next_step,
        "active_brand": brand,
        "brands": brands,
        "scope_id": scope_id,
        "new_research_url": new_research_url,
        "new_content_url": new_content_url,
        "latest_research": latest_research,
        "latest_draft": latest_draft,
        "resumable_job": resumable_job,
        "visual_summary": visual_summary,
    }
    return render(request, "dashboard/home.html", context)
