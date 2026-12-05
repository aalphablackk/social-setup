import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from brands.models import Brand
from research.models import ResearchFinding
from .forms import ContentBriefForm
from .models import ContentDraft, ContentDraftResearchSource
from .services.generation import ContentGenerationError, generate_content_package


@login_required
def content_home(request):
    drafts = ContentDraft.objects.filter(owner=request.user).select_related("brand")
    return render(request, "content/home.html", {"drafts": drafts})


@login_required
def content_create(request):
    form = ContentBriefForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        brand = data["brand"]
        finding = data["research_finding"]
        topic = data["topic"].strip()
        if not topic and not data["direction"].strip() and not finding:
            form.add_error("topic", "Enter a topic, a direction, or select a research finding.")
        elif finding and finding.session.created_by_id != request.user.pk:
            form.add_error("research_finding", "Choose a research finding you own.")
        else:
            if not topic and finding:
                topic = finding.topic or finding.finding[:180]
            brief = {
                **data,
                "topic": topic or data["direction"].strip(),
                "direction": data["direction"].strip(),
            }
            try:
                result = generate_content_package(
                    user=request.user, brief=brief, brand=brand, finding=finding
                )
            except ContentGenerationError as exc:
                form.add_error(None, str(exc))
            else:
                selected = result["ideas"][0]
                with transaction.atomic():
                    draft = ContentDraft(
                        owner=request.user,
                        brand=brand,
                        title=selected["title"],
                        topic=brief["topic"],
                        brief=data["brief"],
                        objective=data["objective"],
                        platform=data["platform"],
                        content_format=data["content_format"],
                        tone=data["tone"],
                        audience=data["audience"] or (brand.target_audience if brand else ""),
                        recognition_goal=data["recognition_goal"],
                        selected_angle=selected,
                        package={**result["package"], "ideas": result["ideas"]},
                    )
                    draft.full_clean()
                    draft.save()
                    if finding:
                        ContentDraftResearchSource.objects.create(
                            draft=draft, finding=finding
                        )
                messages.success(request, "Your content package has been created.")
                return redirect("content:detail", pk=draft.pk)
    return render(request, "content/create.html", {"form": form})


@login_required
def content_detail(request, pk):
    draft = get_object_or_404(
        ContentDraft.objects.select_related("brand").prefetch_related(
            "research_sources__finding__session"
        ),
        pk=pk,
        owner=request.user,
    )
    return render(request, "content/detail.html", {"draft": draft, "package_json": json.dumps(draft.package, ensure_ascii=False, indent=2)})


@login_required
@require_POST
def content_update(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    title = request.POST.get("title", "").strip()
    package_raw = request.POST.get("package", "")
    if not title or len(title) > 200:
        messages.error(request, "Enter a title of 200 characters or fewer.")
        return redirect("content:detail", pk=pk)
    import json
    try:
        package = json.loads(package_raw)
        if not isinstance(package, dict):
            raise ValueError
    except (TypeError, ValueError):
        messages.error(request, "The edited content package is invalid.")
        return redirect("content:detail", pk=pk)
    draft.title = title
    draft.package = package
    draft.save(update_fields=["title", "package", "updated_at"])
    messages.success(request, "Your changes have been saved.")
    return redirect("content:detail", pk=pk)


@login_required
@require_POST
def content_status(request, pk, status):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    if status not in (ContentDraft.Status.APPROVED, ContentDraft.Status.ARCHIVED, ContentDraft.Status.DRAFT):
        messages.error(request, "That content status is not supported.")
    else:
        draft.status = status
        draft.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Content marked as {draft.get_status_display().lower()}.")
    return redirect("content:detail", pk=pk)


@login_required
@require_POST
def content_duplicate(request, pk):
    original = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    duplicate = ContentDraft.objects.create(
        owner=request.user,
        brand=original.brand,
        title=f"{original.title} (copy)"[:200],
        topic=original.topic,
        brief=original.brief,
        objective=original.objective,
        platform=original.platform,
        content_format=original.content_format,
        tone=original.tone,
        audience=original.audience,
        recognition_goal=original.recognition_goal,
        selected_angle=original.selected_angle,
        package=original.package,
    )
    for source in original.research_sources.all():
        ContentDraftResearchSource.objects.create(draft=duplicate, finding=source.finding)
    messages.success(request, "Draft duplicated.")
    return redirect("content:detail", pk=duplicate.pk)


@login_required
@require_POST
def content_delete(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    draft.delete()
    messages.success(request, "Content draft deleted.")
    return redirect("content:home")
