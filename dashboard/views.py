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


from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import reverse

from brands.models import Brand, BrandKnowledge
from research.models import ResearchSession


@login_required
def home(request):
    display_name = request.user.first_name.strip() or request.user.get_username()
    brand = Brand.objects.filter(
        created_by=request.user,
        is_active=True,
    ).first()

    brand_exists = brand is not None
    knowledge_count = (
        BrandKnowledge.objects.filter(brand=brand, is_active=True).count()
        if brand_exists else 0
    )
    brand_brain_complete = knowledge_count > 0
    research_complete = (
        ResearchSession.objects.filter(
            created_by=request.user,
            brand=brand,
            status=ResearchSession.Status.COMPLETED,
        ).exists()
        if brand_exists else False
    )

    preparation_steps = [
        {
            "key": "brand",
            "number": 1,
            "title": "Set up your brand",
            "description": "Add your brand identity, industry, goals and the platforms you use.",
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
            "description": "Give Workbeam useful context about your story, audience, offers, voice and content preferences.",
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
            "description": "Explore audience needs, competitors, trends and evidence-backed content opportunities.",
            "complete": research_complete,
            "url": reverse("research:home"),
            "cta": "Open research",
        },
    ]

    next_step = next(
        (step for step in preparation_steps if not step["complete"]),
        None,
    )
    completed_steps = sum(step["complete"] for step in preparation_steps)

    content_step = {
        "key": "content",
        "number": 4,
        "title": "Create your first content",
        "description": "Turn your ideas, brand context and research into distinctive content packages, including hooks, carousels, captions and calls to action.",
        "complete": False,
        "available": True,
        "url": reverse("content:create"),
        "cta": "Create content",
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
    }
    return render(request, "dashboard/home.html", context)
