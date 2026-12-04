def landing(request):
    """Render the public Workbeam introduction and product tour."""
    from django.urls import reverse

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
            "cta": "Open research workspace",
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
        "description": "Use your brand context and research to create useful captions and carousel content.",
        "complete": False,
        "available": False,
        "cta": "Coming in the Content Engine phase",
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
        # These counters remain placeholders until content workflow models exist.
        "opportunities_count": 12,
        "drafts_count": 4,
        "review_count": 2,
        "scheduled_count": 5,
        "opportunities": [
            {
                "title": "AI tools for everyday developers",
                "description": (
                    "Developers are increasingly interested in practical "
                    "ways AI can remove repetitive work."
                ),
                "signal": "High opportunity",
                "icon": "bi-fire",
            },
            {
                "title": "What I learned building with Django",
                "description": (
                    "Educational developer content with a strong "
                    "human-experience angle."
                ),
                "signal": "Strong relevance",
                "icon": "bi-lightbulb",
            },
            {
                "title": "The beginner developer journey",
                "description": (
                    "Relatable content around learning, mistakes and "
                    "building real projects."
                ),
                "signal": "Growing topic",
                "icon": "bi-graph-up-arrow",
            },
        ],
    }
    return render(request, "dashboard/home.html", context)
