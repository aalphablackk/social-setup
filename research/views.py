from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.views.decorators.http import require_GET, require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
import logging
from urllib.parse import urlparse
from brands.models import Brand

from .models import (
    ResearchFinding,
    ResearchItem,
    ResearchRun,
    ResearchSession,
    ResearchSource,
)
from .services.run import get_user_friendly_error
from .tasks import enqueue_research_run
from research.services.intelligence import ResearchIntelligenceService
from django.http import JsonResponse
from ai_providers.factory import (
    get_enabled_providers,
    get_provider_settings,
)

# Create your views here.
logger = logging.getLogger(__name__)

@login_required
def research_home(request):
    sessions = ResearchSession.objects.filter(
        created_by=request.user
    ).select_related("brand")

    independent_sessions = ResearchSession.objects.filter(
        created_by=request.user,
        brand__isnull=True,
    )

    sessions = (sessions | independent_sessions).order_by("-updated_at")

    brands = Brand.objects.filter(
        created_by=request.user,
        is_active=True,
    )

    return render(
        request,
        "research/research_home.html",
        {
            "sessions": sessions,
            "brands": brands,
        },
    )


@login_required
def research_create(request):
    brands = Brand.objects.filter(
        created_by=request.user,
        is_active=True,
    )

    if request.method == "POST":
        mode = request.POST.get("mode", "")
        depth = request.POST.get("depth", ResearchSession.Depth.STANDARD)
        title = request.POST.get("title", "").strip()
        research_brief = request.POST.get("research_brief", "").strip()
        brand_id = request.POST.get("brand", "").strip()

        error = None
        if mode not in ResearchSession.Mode.values:
            error = "Choose how you want to run this research."
        elif not title or not research_brief:
            error = "Add a title and describe what you want to research."
        elif len(title) > 200:
            error = "Keep the research title to 200 characters or fewer."
        elif (
            mode == ResearchSession.Mode.CONNECTED
            and not brands.exists()
        ):
            error = "Create a brand first, or choose independent research."
        elif mode == ResearchSession.Mode.CONNECTED and not brand_id:
            error = "Choose a brand for this research session."
        elif (
            mode == ResearchSession.Mode.CONNECTED
            and not brand_id.isdigit()
        ):
            error = "Choose a valid brand."

        if error:
            return render(
                request,
                "research/research_create.html",
                {
                    "brands": brands,
                    "error": error,
                    "form_data": request.POST,
                },
                status=400,
            )

        if depth not in ResearchSession.Depth.values:
            depth = ResearchSession.Depth.STANDARD

        brand = None
        if mode == ResearchSession.Mode.CONNECTED:
            brand = get_object_or_404(brands, pk=brand_id)

        session = ResearchSession.objects.create(
            created_by=request.user,
            brand=brand,
            mode=mode,
            depth=depth,
            title=title,
            research_brief=research_brief,
        )
        messages.success(
            request,
            "Research session created. You can start general web research now, or add websites to focus the search.",
        )
        return redirect("research:detail", pk=session.pk)

    # Follow dashboard links without automatically creating or running anything.
    requested_brand = request.GET.get("brand")
    chosen_brand = next(
        (brand for brand in brands if str(brand.pk) == requested_brand), None,
    )
    return render(
        request,
        "research/research_create.html",
        {
            "brands": brands,
            "form_data": (
                {"mode": ResearchSession.Mode.CONNECTED, "brand": str(chosen_brand.pk)}
                if chosen_brand else {}
            ),
        },
    )


@login_required
def research_detail(request, pk):
    session = get_object_or_404(
        ResearchSession.objects.select_related("brand"),
        pk=pk,
        created_by=request.user,
    )

    sources = session.sources.filter(is_active=True)

    runs = session.runs.all()
    latest_run = runs.first()

    # All evidence collected for this research session
    items = (
        ResearchItem.objects
        .filter(source__session=session)
        .select_related("source")
        .distinct()
    )

    # All findings accumulated across research runs
    findings = session.findings.all()

    intelligence_service = ResearchIntelligenceService()

    what_matters_now = (
        intelligence_service.get_what_matters_now(
            session=session,
            limit=5,
        )
    )

    finding_counts = {
        row["finding_type"]: row["total"]
        for row in findings.values("finding_type").annotate(total=Count("pk"))
    }
    signal_counts = [
        {"label": label, "count": finding_counts.get(finding_type, 0)}
        for finding_type, label in ResearchFinding.FindingType.choices
        if finding_counts.get(finding_type, 0)
    ]

    confidence_order = {
        "high": 0,
        "medium": 1,
        "low": 2,
    }

    ordered_findings = sorted(
        findings,
        key=lambda finding: (
            confidence_order.get(
                finding.confidence,
                3,
            ),
            finding.created_at,
        ),
    )


    key_findings = ordered_findings[:5]
    all_findings = ordered_findings[5:]
    provider_settings = get_provider_settings()
    enabled_providers = get_enabled_providers()

    return render(
        request,
        "research/research_detail.html",
        {
            "session": session,
            "sources": sources,
            "items": items,
            "findings": findings,
            "key_findings": key_findings,
            "signal_counts": signal_counts,
            "all_findings": all_findings,
            "latest_run": latest_run,
            "runs": runs,
            "what_matters_now": what_matters_now,
            "enabled_providers": enabled_providers,
            "default_provider": provider_settings.default_provider,
            "show_provider_selector": len(enabled_providers) > 1,
        },
    )

@login_required
def research_source_add(request, pk):
    if request.method != "POST":
        session = get_object_or_404(
            ResearchSession,
            pk=pk,
            created_by=request.user,
        )
        return render(
            request,
            "research/research_source_add.html",
            {"session": session, "form_data": {}},
        )

    # Lock the session while checking for duplicates and saving the source.
    # This keeps two simultaneous requests from adding the same website.
    with transaction.atomic():
        session = get_object_or_404(
            ResearchSession.objects.select_for_update(),
            pk=pk,
            created_by=request.user,
        )

        source_type = request.POST.get("source_type")
        name = request.POST.get("name", "").strip()
        url = request.POST.get("url", "").strip()

        error = None
        if source_type != ResearchSource.SourceType.WEB:
            error = "Web sources are the only source type supported right now."
        elif not name:
            error = "Enter a name for this source."
        elif len(name) > 255:
            error = "Keep the source name to 255 characters or fewer."
        elif len(url) > 1000:
            error = "The website address is too long."
        elif url:
            try:
                URLValidator(schemes=["http", "https"])(url)
            except ValidationError:
                error = "Enter a valid web address starting with http:// or https://."

        active_sources = list(
            session.sources.filter(
                source_type=ResearchSource.SourceType.WEB,
                is_active=True,
            )
        )

        if not error and url:
            domain = (urlparse(url).hostname or "").lower().removeprefix("www.")
            existing_domains = {
                (urlparse(source.url).hostname or "").lower().removeprefix("www.")
                for source in active_sources
                if source.url
            }
            if domain in existing_domains:
                error = "This website has already been added to this research session."
        elif not error and any(not source.url for source in active_sources):
            error = (
                "A general web source is already added. Add a website address "
                "to include another source."
            )

        if error:
            return render(
                request,
                "research/research_source_add.html",
                {
                    "session": session,
                    "error": error,
                    "form_data": request.POST,
                },
                status=400,
            )

        if url:
            # Website sources focus future searches on selected domains.
            session.sources.filter(
                source_type=ResearchSource.SourceType.WEB,
                is_active=True,
                url="",
            ).update(is_active=False)
        else:
            # A general source switches the session back to wider web search.
            session.sources.filter(
                source_type=ResearchSource.SourceType.WEB,
                is_active=True,
            ).update(is_active=False)

        ResearchSource.objects.create(
            session=session,
            source_type=source_type,
            name=name,
            url=url,
        )

    return redirect("research:detail", pk=session.pk)


def _enqueue_research_run_safely(run_id):
    try:
        enqueue_research_run(run_id)
    except Exception as exc:
        logger.exception("Could not queue research run %s", run_id)
        run = (
            ResearchRun.objects
            .select_related("session")
            .filter(pk=run_id)
            .first()
        )
        if run and run.status in (
            ResearchRun.Status.PENDING,
            ResearchRun.Status.RUNNING,
        ):
            failed_at = timezone.now()
            run.status = ResearchRun.Status.FAILED
            run.stage = ResearchRun.Stage.FAILED
            run.stage_message = "Research could not be started."
            run.error_message = get_user_friendly_error(exc)
            run.completed_at = failed_at
            run.last_activity_at = failed_at
            run.save(
                update_fields=[
                    "status",
                    "stage",
                    "stage_message",
                    "error_message",
                    "completed_at",
                    "last_activity_at",
                ]
            )
            ResearchSession.objects.filter(
                pk=run.session_id
            ).update(status=ResearchSession.Status.FAILED)


@login_required
@require_POST
def research_run(request, pk):
    posted_depth = request.POST.get("depth")

    # Claim the session and create its run in one transaction. The worker
    # cannot see the run until the transaction commits.
    with transaction.atomic():
        session = get_object_or_404(
            ResearchSession.objects.select_for_update(),
            pk=pk,
            created_by=request.user,
        )

        if session.status == ResearchSession.Status.RESEARCHING:
            return redirect("research:detail", pk=session.pk)

        provider_settings = get_provider_settings()
        enabled_providers = get_enabled_providers()
        provider_name = request.POST.get(
            "provider",
            provider_settings.default_provider,
        )

        if provider_name not in enabled_providers:
            return JsonResponse(
                {
                    "error": (
                        "The selected AI provider is disabled "
                        "or unavailable."
                    )
                },
                status=400,
            )

        if posted_depth in ResearchSession.Depth.values:
            session.depth = posted_depth

        session.status = ResearchSession.Status.RESEARCHING
        session.save(update_fields=["depth", "status", "updated_at"])

        run = ResearchRun.objects.create(
            session=session,
            depth=session.depth,
            provider=provider_name,
            status=ResearchRun.Status.PENDING,
            stage=ResearchRun.Stage.PLANNING,
            stage_message="Waiting for the research worker...",
        )

        transaction.on_commit(
            lambda run_id=run.pk: _enqueue_research_run_safely(run_id)
        )

    return redirect("research:detail", pk=session.pk)


@login_required
@require_GET
def research_run_status(request, pk):
    session = get_object_or_404(
        ResearchSession,
        pk=pk,
        created_by=request.user,
    )

    run = session.runs.first()

    # A rerun is claimed before its worker creates the new run row. Do not
    # report the previous run's completed/failed state during that short gap.
    if (
        session.status == ResearchSession.Status.RESEARCHING
        and (not run or run.status != ResearchRun.Status.RUNNING)
    ):
        return JsonResponse({
            "status": "pending",
            "stage": (
                run.stage
                if run and run.status == ResearchRun.Status.PENDING
                else "pending"
            ),
            "message": (
                run.stage_message
                if run
                and run.status == ResearchRun.Status.PENDING
                and run.stage_message
                else "Your research is starting."
            ),
            "search_count": (
                run.search_count
                if run and run.status == ResearchRun.Status.PENDING
                else 0
            ),
            "result_count": (
                run.result_count
                if run and run.status == ResearchRun.Status.PENDING
                else 0
            ),
            "error": None,
        })

    if session.status == ResearchSession.Status.FAILED and (
        not run or run.status != ResearchRun.Status.FAILED
    ):
        return JsonResponse({
            "status": "failed",
            "stage": "failed",
            "message": "Research could not be completed. Please try again.",
            "search_count": 0,
            "result_count": 0,
            "error": "Research could not be completed. Please try again.",
        })

    if not run:
        return JsonResponse({
            "status": "idle",
            "stage": None,
            "message": "No research run has started.",
        })

    return JsonResponse({
        "status": run.status,
        "stage": run.stage,
        "message": run.stage_message,
        "search_count": run.search_count,
        "result_count": run.result_count,
        "error": run.error_message if run.status == "failed" else None,
    })

@login_required
@require_POST
def research_source_remove(request, pk, source_pk):

    session = get_object_or_404(
        ResearchSession,
        pk=pk,
        created_by=request.user,
    )

    source = get_object_or_404(
        ResearchSource,
        pk=source_pk,
        session=session,
        is_active=True,
    )

    source.is_active = False
    source.save(update_fields=["is_active"])

    return redirect("research:detail", pk=session.pk)