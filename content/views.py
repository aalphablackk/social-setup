from copy import deepcopy
import logging
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from brands.models import Brand
from research.models import ResearchFinding
from ai_providers.factory import (
    get_available_providers,
    get_available_image_providers,
    get_automatic_free_image_providers,
    get_provider_model_name,
    get_user_provider_preference,
    get_image_model_name,
    resolve_ai_provider_name,
    resolve_image_provider_name,
)
from .forms import ContentBriefForm
from .models import ContentDraft, ContentDraftResearchSource, CarouselVisualJob, CarouselSlideAsset
from .services.generation import ContentGenerationError, generate_content_package
from .services.visuals import compose_carousel_slide

logger = logging.getLogger(__name__)


def _copy_carousel_assets(source, target):
    """Copy stored artwork to independent owner/draft-scoped files."""
    for asset in source.carousel_assets.all():
        copied = CarouselSlideAsset(
            draft=target,
            slide_number=asset.slide_number,
            provider_name=asset.provider_name,
            model_name=asset.model_name,
            art_direction=asset.art_direction,
            prompt_version=asset.prompt_version,
            prompt_hash=asset.prompt_hash,
            width=asset.width,
            height=asset.height,
            status=asset.status,
            is_stale=asset.is_stale,
            error_message=asset.error_message,
        )
        for field_name in ("background_image", "image"):
            source_file = getattr(asset, field_name)
            if source_file:
                source_file.open("rb")
                try:
                    image_bytes = source_file.read()
                finally:
                    source_file.close()
                getattr(copied, field_name).save(
                    f"slide-{asset.slide_number}-{field_name}.png",
                    ContentFile(image_bytes),
                    save=False,
                )
        copied.full_clean()
        copied.save()


def _recompose_changed_slide_assets(draft, previous_package, updated_package):
    """Refresh final PNGs from saved source artwork when slide copy changes."""
    previous_slides = previous_package.get("carousel", [])
    updated_slides = updated_package.get("carousel", [])
    refreshed = 0
    failed = 0
    for asset in draft.carousel_assets.all():
        index = asset.slide_number - 1
        if index >= len(previous_slides) or index >= len(updated_slides):
            continue
        previous_slide = previous_slides[index]
        updated_slide = updated_slides[index]
        copy_changed = (
            previous_slide.get("heading") != updated_slide.get("heading")
            or previous_slide.get("body") != updated_slide.get("body")
        )
        direction_changed = (
            previous_slide.get("visual_direction") != updated_slide.get("visual_direction")
        )
        if not copy_changed and not direction_changed:
            continue
        if direction_changed and not copy_changed:
            asset.status = CarouselSlideAsset.Status.FAILED
            asset.is_stale = True
            asset.error_message = (
                "The visual direction changed. Regenerate this slide to apply the new art direction."
            )
            asset.save(update_fields=["status", "is_stale", "error_message", "updated_at"])
            failed += 1
            continue
        if not asset.background_image:
            asset.status = CarouselSlideAsset.Status.FAILED
            asset.is_stale = True
            asset.error_message = (
                "Slide text changed, but no source artwork is available to refresh the image. "
                "Regenerate or upload a replacement visual."
            )
            asset.save(update_fields=["status", "is_stale", "error_message", "updated_at"])
            failed += 1
            continue
        old_image_name = asset.image.name if asset.image else ""
        new_image_name = ""
        try:
            asset.background_image.open("rb")
            try:
                background = asset.background_image.read()
            finally:
                asset.background_image.close()
            rendered = compose_carousel_slide(
                background,
                draft=draft,
                slide=updated_slide,
                slide_number=asset.slide_number,
                slide_count=len(updated_slides),
                art_direction=asset.art_direction,
            )
            asset.image.save(
                f"slide-{asset.slide_number}.png",
                ContentFile(rendered),
                save=False,
            )
            new_image_name = asset.image.name
            asset.status = CarouselSlideAsset.Status.READY
            asset.is_stale = direction_changed
            asset.error_message = (
                "Text was refreshed, but the visual direction changed. Regenerate to apply the new art direction."
                if direction_changed else ""
            )
            asset.width = 1080
            asset.height = 1350
            asset.save(update_fields=[
                "image", "status", "is_stale", "error_message", "width", "height", "updated_at",
            ])
        except Exception:
            if new_image_name and new_image_name != old_image_name:
                asset.image.storage.delete(new_image_name)
            asset.status = CarouselSlideAsset.Status.FAILED
            asset.is_stale = True
            asset.error_message = (
                "Slide text changed, but the image could not be refreshed. "
                "Regenerate or upload a replacement visual."
            )
            asset.save(update_fields=["status", "is_stale", "error_message", "updated_at"])
            failed += 1
        else:
            if old_image_name and old_image_name != asset.image.name:
                try:
                    asset.image.storage.delete(old_image_name)
                except Exception:
                    logger.exception(
                        "Could not remove replaced carousel image %s for asset=%s.",
                        old_image_name,
                        asset.pk,
                    )
            refreshed += 1
    return refreshed, failed


def _create_editable_copy(draft):
    """Fork an approved content snapshot into a separate editable draft."""
    with transaction.atomic():
        copied = ContentDraft.objects.create(
            owner=draft.owner,
            brand=draft.brand,
            title=draft.title,
            topic=draft.topic,
            brief=draft.brief,
            objective=draft.objective,
            platform=draft.platform,
            content_format=draft.content_format,
            tone=draft.tone,
            audience=draft.audience,
            recognition_goal=draft.recognition_goal,
            selected_angle=draft.selected_angle,
            package=draft.package,
            ai_provider=draft.ai_provider,
            ai_model=draft.ai_model,
        )
        for source in draft.research_sources.all():
            ContentDraftResearchSource.objects.create(draft=copied, finding=source.finding)
        _copy_carousel_assets(draft, copied)
    return copied

@login_required
def content_home(request):
    owned_drafts = ContentDraft.objects.filter(owner=request.user)
    status = request.GET.get("status", "all").strip().lower()
    allowed_statuses = {
        "draft": ContentDraft.Status.DRAFT,
        "approved": ContentDraft.Status.APPROVED,
        "archived": ContentDraft.Status.ARCHIVED,
    }
    if status not in {"all", *allowed_statuses}:
        status = "all"

    drafts = owned_drafts.select_related("brand")
    if status in allowed_statuses:
        drafts = drafts.filter(status=allowed_statuses[status])

    search_query = request.GET.get("q", "").strip()[:100]
    if search_query:
        from django.db.models import Q
        drafts = drafts.filter(Q(title__icontains=search_query) | Q(topic__icontains=search_query))

    status_counts = {
        "all": owned_drafts.count(),
        "draft": owned_drafts.filter(status=ContentDraft.Status.DRAFT).count(),
        "approved": owned_drafts.filter(status=ContentDraft.Status.APPROVED).count(),
        "archived": owned_drafts.filter(status=ContentDraft.Status.ARCHIVED).count(),
    }
    return render(request, "content/home.html", {
        "drafts": drafts,
        "active_status": status,
        "status_counts": status_counts,
        "search_query": search_query,
        "result_count": drafts.count(),
    })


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
                selected_provider = data["provider"]
                selected_model = get_provider_model_name(selected_provider)
                result = generate_content_package(
                    user=request.user,
                    brief=brief,
                    brand=brand,
                    finding=finding,
                    provider_name=selected_provider,
                    model_name=selected_model,
                    operation="content_package",
                    usage_context={
                        "user_id": request.user.pk,
                        "brand_id": brand.pk if brand else None,
                    },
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
                        ai_provider=selected_provider,
                        ai_model=selected_model,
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
            "research_sources__finding__session",
            "carousel_assets", "visual_jobs",
        ),
        pk=pk,
        owner=request.user,
    )
    preference = get_user_provider_preference(request.user)
    provider_choices = list(get_available_providers().items())
    selected_image_preference = preference.image_operation_overrides.get(
        "carousel_visuals", preference.default_image_provider
    )
    image_provider_labels = get_available_image_providers()
    free_image_available = bool(get_automatic_free_image_providers())
    image_provider_choices = []
    if free_image_available or selected_image_preference == "auto_free":
        image_provider_choices.append({
            "key": "auto_free",
            "label": "Automatic (free providers only)",
            "model": "Cloudflare → Pollinations (Horde only with opt-in)",
            "cost_note": "Tries Cloudflare then Pollinations; Stable Horde is included only with explicit privacy opt-in. Never falls back to paid providers.",
        })
    for provider_key, provider_label in image_provider_labels.items():
        image_model = get_image_model_name(provider_key)
        if provider_key == "cloudflare":
            cost_note = (
                "Workers Free only. Daily use is guarded to a configured neuron budget; "
                "the account must remain on Workers Free. FLUX.1 schnell controls steps, not output dimensions."
            )
        elif provider_key == "pollinations":
            cost_note = (
                "Classic no-key endpoint: one image per 45 seconds per shared IP, scaled within 768×768. It burns in a Pollinations wordmark; prompts go to an external service. Benchmark carefully before approval."
            )
        elif provider_key == "stable_horde":
            cost_note = (
                "Free community GPU queue with variable waits and quality. Manual use only unless privacy opt-in is enabled; do not send confidential material."
            )
        elif provider_key == "gemini" and image_model == "gemini-3.1-flash-image":
            cost_note = (
                "Paid Standard API tier (no free tier for this model): about $0.067 per 1K image, "
                "plus $0.50 per 1M text/image input tokens. Account terms, taxes and currency conversion may change charges."
            )
        elif provider_key == "openai" and image_model == "gpt-image-2.6-flare":
            cost_note = (
                "Direct Images API Standard rates: $8 per 1M image-input tokens, $30 per 1M image-output tokens "
                "and $5 per 1M text-input tokens. This text-only request mainly incurs text input and image output; "
                "exact per-image cost depends on usage and resolution."
            )
        else:
            cost_note = "No reliable estimate is configured for this model."
        image_provider_choices.append({
            "key": provider_key,
            "label": provider_label,
            "model": image_model,
            "cost_note": cost_note,
        })
    operations = ("content_package", "carousel", "caption", "hashtags", "talking_head", "carousel_visuals")
    effective_providers = {}
    for operation in operations:
        try:
            if operation == "carousel_visuals":
                effective_providers[operation] = resolve_image_provider_name(
                    user=request.user,
                    operation=operation,
                )
            else:
                effective_providers[operation] = resolve_ai_provider_name(
                    user=request.user,
                    operation=operation,
                )
        except ValueError:
            effective_providers[operation] = ""

    try:
        effective_image_model = get_image_model_name(
            effective_providers.get("carousel_visuals", "")
        ) if effective_providers.get("carousel_visuals") else ""
    except ValueError:
        effective_image_model = ""
    effective_image_cost_note = next(
        (
            item["cost_note"]
            for item in image_provider_choices
            if item["key"] == effective_providers.get("carousel_visuals")
        ),
        "Check provider billing for current rates.",
    )
    asset_map = {asset.slide_number: asset for asset in draft.carousel_assets.all()}
    carousel_visual_slides = [
        {
            **slide,
            "slide_number": index,
            "asset": asset_map.get(index),
        }
        for index, slide in enumerate(draft.package.get("carousel", []), start=1)
    ]
    return render(request, "content/detail.html", {
        "draft": draft,
        "provider_choices": provider_choices,
        "image_provider_choices": image_provider_choices,
        "effective_providers": effective_providers,
        "effective_image_model": effective_image_model,
        "selected_image_preference": selected_image_preference,
        "effective_image_cost_note": effective_image_cost_note,
        "carousel_visual_slides": carousel_visual_slides,
        "visual_jobs": draft.visual_jobs.all()[:5],
        "art_direction_choices": CarouselVisualJob.ArtDirection.choices,
        "has_visual_assets": draft.carousel_assets.filter(is_stale=False).exclude(image="").exists(),
        "provider_preference": preference,
    })


@login_required
def content_edit(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    existing_groups = {
        group.get("category"): group
        for group in draft.package.get("hashtags", [])
        if isinstance(group, dict)
    }
    hashtag_fields = [
        {"key": "niche_topic", "label": "Niche / topic"},
        {"key": "audience_community", "label": "Audience / community"},
        {"key": "industry", "label": "Industry"},
        {"key": "brand", "label": "Brand"},
        {"key": "platform_context", "label": "Platform / context"},
    ]
    for field in hashtag_fields:
        field["tags"] = "\n".join(existing_groups.get(field["key"], {}).get("tags", []))
    return render(request, "content/edit.html", {
        "draft": draft,
        "hashtag_fields": hashtag_fields,
    })


@login_required
@require_POST
def content_update(request, pk):
    draft = get_object_or_404(ContentDraft, pk=pk, owner=request.user)
    title = request.POST.get("title", "").strip()
    if not title or len(title) > 200:
        messages.error(request, "Enter a title of 200 characters or fewer.")
        return redirect("content:detail", pk=pk)

    previous_package = deepcopy(draft.package)
    package = deepcopy(draft.package)
    text_limits = {
        "hook": 500, "caption": 5000, "cta": 500,
        "explanation": 1800, "presentation": 1800, "claim_notes": 1500,
    }
    for field, limit in text_limits.items():
        value = request.POST.get(field, "").strip()
        if len(value) > limit:
            messages.error(request, f"{field.replace('_', ' ').title()} is too long.")
            return redirect("content:detail", pk=pk)
        package[field] = value

    slides = package.get("carousel", [])
    for index, slide in enumerate(slides):
        heading = request.POST.get(f"slide_heading_{index}", "").strip()
        body = request.POST.get(f"slide_body_{index}", "").strip()
        visual = request.POST.get(f"slide_visual_{index}", "").strip()
        if not heading or not body or len(heading) > 120 or len(body) > 900 or len(visual) > 300:
            messages.error(request, f"Check the heading, body and visual direction for slide {index + 1}.")
            return redirect("content:detail", pk=pk)
        slide["heading"] = heading
        slide["body"] = body
        slide["visual_direction"] = visual
    package["carousel"] = slides

    hashtag_categories = (
        "niche_topic", "audience_community", "industry", "brand", "platform_context",
    )
    existing_groups = {
        group.get("category"): group
        for group in package.get("hashtags", [])
        if isinstance(group, dict)
    }
    cleaned_groups = []
    for category in hashtag_categories:
        post_key = f"hashtags_{category}"
        if post_key not in request.POST:
            if category in existing_groups:
                cleaned_groups.append(existing_groups[category])
            continue
        raw_tags = request.POST.get(post_key, "")
        tags = [tag.strip().lstrip("#") for tag in raw_tags.replace(",", "\n").splitlines() if tag.strip()]
        if len(tags) > 8 or any(
            len(tag) > 60 or not re.fullmatch(r"[A-Za-z0-9_]{2,60}", tag)
            for tag in tags
        ):
            messages.error(request, f"Check the {category.replace('_', ' ')} hashtag list.")
            return redirect("content:detail", pk=pk)
        if tags:
            cleaned_groups.append({
                "category": category,
                "tags": [f"#{tag}" for tag in tags],
                "provenance": "user_edited",
            })
    package["hashtags"] = cleaned_groups

    strategy = package.get("strategy")
    if isinstance(strategy, dict):
        strategy_fields = {
            "strategy_audience_stage": ("audience_stage", {"unaware", "problem_aware", "solution_aware", "ready_to_act", "community"}),
            "strategy_primary_engagement_action": ("primary_engagement_action", {"comment", "save", "share", "follow", "dm", "click", "none"}),
            "strategy_monetization_fit": ("monetization_fit", {"none", "own_product_service", "lead_generation", "affiliate", "sponsorship", "membership", "platform_native"}),
            "strategy_conversion_destination": ("conversion_destination", {"none", "profile", "website", "dm", "booking", "product_page", "lead_form"}),
            "strategy_success_metric": ("success_metric", {"meaningful_replies", "comments", "saves", "shares", "profile_visits", "dms", "clicks", "leads", "purchases"}),
        }
        for post_key, (field, allowed) in strategy_fields.items():
            value = request.POST.get(post_key, strategy.get(field, "none")).strip()
            if value not in allowed:
                messages.error(request, "Choose a supported engagement and monetization strategy.")
                return redirect("content:detail", pk=pk)
            strategy[field] = value
        for post_key, field in (
            ("strategy_conversation_prompt", "conversation_prompt"),
            ("strategy_conversion_note", "conversion_note"),
            ("strategy_offer_reference", "offer_reference"),
        ):
            value = request.POST.get(post_key, strategy.get(field, "")).strip()
            limit = 180 if field == "offer_reference" else 500
            if len(value) > limit or (field != "offer_reference" and not value):
                messages.error(request, "Check the engagement and monetization strategy text.")
                return redirect("content:detail", pk=pk)
            strategy[field] = value
        package["strategy"] = strategy

    script = package.get("talking_head")
    if isinstance(script, dict):
        script_fields = {
            "script_spoken_hook": ("spoken_hook", 500),
            "script_body": ("script", 6000),
            "script_closing": ("closing", 500),
            "script_delivery_notes": ("delivery_notes", 1000),
        }
        for post_key, (field, limit) in script_fields.items():
            value = request.POST.get(post_key, "").strip()
            if not value or len(value) > limit:
                messages.error(request, f"Check the {field.replace('_', ' ')} field.")
                return redirect("content:detail", pk=pk)
            script[field] = value

        script_list_fields = {
            "script_beats": ("beats", 8, 180),
            "script_on_screen_text": ("on_screen_text", 8, 120),
        }
        for post_key, (field, max_items, max_length) in script_list_fields.items():
            values = [
                line.strip()
                for line in request.POST.get(post_key, "").splitlines()
                if line.strip()
            ]
            if len(values) > max_items or any(len(value) > max_length for value in values):
                messages.error(request, f"Check the {field.replace('_', ' ')} list.")
                return redirect("content:detail", pk=pk)
            script[field] = values

        package["talking_head"] = script

    was_approved = draft.status == ContentDraft.Status.APPROVED
    if was_approved:
        draft = _create_editable_copy(draft)
    draft.title = title
    draft.package = package
    draft.save(update_fields=["title", "package", "updated_at"])
    refreshed_assets, failed_assets = _recompose_changed_slide_assets(
        draft,
        previous_package,
        package,
    )
    if refreshed_assets:
        messages.info(
            request,
            f"{refreshed_assets} slide visual(s) were refreshed from saved artwork without another image-generation request.",
        )
    if failed_assets:
        messages.warning(
            request,
            f"{failed_assets} slide visual(s) need regeneration or a replacement image after the text edit.",
        )
    messages.success(
        request,
        "Your edits were saved as a new draft. The approved version is unchanged."
        if was_approved else "Your content edits have been saved.",
    )
    return redirect("content:detail", pk=draft.pk)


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
    with transaction.atomic():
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
            ai_provider=original.ai_provider,
            ai_model=original.ai_model,
        )
        for source in original.research_sources.all():
            ContentDraftResearchSource.objects.create(draft=duplicate, finding=source.finding)
        _copy_carousel_assets(original, duplicate)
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
    allowed = {"all", "carousel", "caption", "hashtags", "talking_head", "hook", "cta", "explanation", "presentation"}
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
    operation = {
        "all": "content_package",
        "carousel": "carousel",
        "caption": "caption",
        "talking_head": "talking_head",
        "hashtags": "hashtags",
    }.get(section, "content_package")
    requested_provider = request.POST.get("provider", "").strip() or None
    try:
        selected_provider = resolve_ai_provider_name(
            user=request.user,
            operation=operation,
            provider_name=requested_provider,
        )
        selected_model = get_provider_model_name(selected_provider)
        generated = generate_content_package(
            user=request.user, brief=brief, brand=draft.brand, finding=finding,
            selected_angle=draft.selected_angle,
            provider_name=selected_provider,
            model_name=selected_model,
            operation=operation,
        )
    except (ContentGenerationError, ValueError) as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)

    was_approved = draft.status == ContentDraft.Status.APPROVED
    if was_approved:
        draft = _create_editable_copy(draft)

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
    draft.ai_provider = selected_provider
    draft.ai_model = selected_model
    draft.save(update_fields=[
        "package", "selected_angle", "title", "ai_provider", "ai_model", "updated_at"
    ])
    if section in ("all", "carousel"):
        draft.carousel_assets.update(
            status=CarouselSlideAsset.Status.FAILED,
            is_stale=True,
            error_message="Carousel copy changed. Regenerate the slide visuals before exporting.",
        )
    messages.success(
        request,
        f"{section.replace('_', ' ').title()} regenerated in a new draft. The approved version is unchanged."
        if was_approved else f"{section.replace('_', ' ').title()} regenerated. Other sections were preserved.",
    )
    return redirect("content:detail", pk=draft.pk)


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
    requested_provider = request.POST.get("provider", "").strip() or None
    try:
        selected_provider = resolve_ai_provider_name(
            user=request.user,
            operation="content_package",
            provider_name=requested_provider,
        )
        selected_model = get_provider_model_name(selected_provider)
        generated = generate_content_package(
            user=request.user, brief=brief, brand=draft.brand, finding=finding,
            selected_angle=selected,
            provider_name=selected_provider,
            model_name=selected_model,
            operation="content_package",
        )
    except (ContentGenerationError, ValueError) as exc:
        messages.error(request, str(exc))
        return redirect("content:detail", pk=pk)
    target_draft = _create_editable_copy(draft) if draft.status == ContentDraft.Status.APPROVED else draft
    target_draft.selected_angle = selected
    target_draft.title = selected["title"]
    target_draft.package = {**generated["package"], "ideas": ideas}
    target_draft.ai_provider = selected_provider
    target_draft.ai_model = selected_model
    target_draft.save(update_fields=[
        "selected_angle", "title", "package", "ai_provider", "ai_model", "updated_at"
    ])
    target_draft.carousel_assets.update(
        status=CarouselSlideAsset.Status.FAILED,
        is_stale=True,
        error_message="The content angle changed. Regenerate the slide visuals before exporting.",
    )
    if target_draft.pk != draft.pk:
        messages.success(request, "A new draft was created. Your approved content remains unchanged.")
    else:
        messages.success(request, "Content has been rebuilt around your selected angle.")
    return redirect("content:detail", pk=target_draft.pk)
