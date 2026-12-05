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



@login_required
@require_POST
def content_regenerate(request, pk, section):
    draft = get_object_or_404(
        ContentDraft.objects.select_related("brand").prefetch_related("research_sources__finding"),
        pk=pk,
        owner=request.user,
    )
    allowed = {"all", "carousel", "caption", "talking_head", "hook", "cta", "explanation", "presentation"}
    if section not in allowed:
        messages.error(request, "That content section cannot be regenerated.")
        return redirect("content:detail", pk=pk)
    finding_link = draft.research_sources.first()
    finding = finding_link.finding if finding_link else None
    brief = {
        "topic": draft.topic, "direction": "", "brief": draft.brief,
        "objective": draft.objective, "platform": draft.platform,
        "content_format": draft.content_format, "tone": draft.tone,
        "audience": draft.audience, "recognition_goal": draft.recognition_goal,
    }
    try:
        generated = generate_content_package(
            user=request.user, brief=brief, brand=draft.brand, finding=finding,
            selected_angle=draft.selected_angle,
        )
    except ContentGenerationError as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)

    package = dict(draft.package)
    if section == "all":
        package = {**generated["package"], "ideas": generated["ideas"]}
        draft.selected_angle = generated["ideas"][0]
        draft.title = generated["ideas"][0]["title"]
    elif section in ("carousel", "talking_head"):
        package[section] = generated["package"][section]
    else:
        package[section] = generated["package"][section]
    draft.package = package
    draft.save(update_fields=["package", "selected_angle", "title", "updated_at"])
    messages.success(request, f"{section.replace('_', ' ').title()} regenerated. Other sections were preserved.")
    return redirect("content:detail", pk=pk)


@login_required
@require_POST
def content_select_angle(request, pk):
    draft = get_object_or_404(
        ContentDraft.objects.select_related("brand").prefetch_related("research_sources__finding"),
        pk=pk,
        owner=request.user,
    )
    angle_index = request.POST.get("angle_index", "")
    ideas = draft.package.get("ideas", [])
    if not angle_index.isdigit() or int(angle_index) >= len(ideas):
        messages.error(request, "Choose one of the available content angles.")
        return redirect("content:detail", pk=pk)
    selected = ideas[int(angle_index)]
    finding_link = draft.research_sources.first()
    finding = finding_link.finding if finding_link else None
    brief = {
        "topic": draft.topic, "direction": "", "brief": draft.brief,
        "objective": draft.objective, "platform": draft.platform,
        "content_format": draft.content_format, "tone": draft.tone,
        "audience": draft.audience, "recognition_goal": draft.recognition_goal,
    }
    try:
        generated = generate_content_package(
            user=request.user, brief=brief, brand=draft.brand, finding=finding,
            selected_angle=selected,
        )
    except ContentGenerationError as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)
    draft.selected_angle = selected
    draft.title = selected["title"]
    draft.package = {**generated["package"], "ideas": ideas}
    draft.save(update_fields=["selected_angle", "title", "package", "updated_at"])
    messages.success(request, "Content has been rebuilt around your selected angle.")
    return redirect("content:detail", pk=pk)
