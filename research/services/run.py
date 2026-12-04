import logging

from django.db import transaction
from django.utils import timezone
from google.genai import errors as gemini_errors

from ai_providers.factory import get_enabled_providers, get_provider_settings
from research.models import ResearchFinding, ResearchRun
from research.services.analyzer import ResearchAnalyzer
from research.services.web import WebResearchService


logger = logging.getLogger(__name__)


def get_user_friendly_error(exc):
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        status_code = getattr(exc, "code", None)
    if status_code is None:
        status_code = getattr(
            getattr(exc, "response", None),
            "status_code",
            None,
        )
    try:
        status_code = int(status_code)
    except (TypeError, ValueError):
        status_code = None

    message = str(exc).lower()

    if status_code in (408, 425, 429, 500, 502, 503, 504) or any(
        str(code) in message for code in (429, 503)
    ):
        if status_code == 429 or "429" in message or "resource_exhausted" in message:
            return (
                "A research service is busy or has reached a usage limit. "
                "Workbeam will try again shortly."
            )
        return (
            "A research service is temporarily unavailable. "
            "Workbeam will try again shortly."
        )

    if isinstance(exc, gemini_errors.ClientError) and status_code in (401, 403):
        return (
            "The AI service could not authorize this request. "
            "Please check the provider configuration."
        )

    error_name = type(exc).__name__.lower()
    if any(
        marker in error_name
        for marker in ("timeout", "connection", "connecterror")
    ):
        return (
            "Workbeam could not connect to a research service. "
            "Please try again in a moment."
        )

    if (
        "no research evidence" in message
        or "does not contain usable content" in message
    ):
        return (
            "Workbeam could not find enough useful information. "
            "Try a broader topic or add a website to focus the search."
        )

    if (
        "invalid response format" in message
        or "invalid research plan json" in message
    ):
        return (
            "Workbeam could not prepare a valid research plan. "
            "Please try again."
        )

    if "tavily_api_key" in message and (
        "not configured" in message or "missing" in message
    ):
        return (
            "Web research is not configured correctly. "
            "Please contact the administrator."
        )

    if "api_key" in message and (
        "not configured" in message or "missing" in message
    ):
        return (
            "The selected AI service is not configured correctly. "
            "Please contact the administrator."
        )

    return (
        "Research could not be completed due to an unexpected error. "
        "Please try again."
    )


class ResearchRunService:
    def _update_stage(self, run, stage, message):
        run.stage = stage
        run.stage_message = message
        run.last_activity_at = timezone.now()
        run.save(
            update_fields=[
                "stage",
                "stage_message",
                "last_activity_at",
            ]
        )

    def execute(self, session, provider_name=None, run=None):
        """
        Execute a research run.

        A run can be supplied by the background worker. If it is omitted,
        a new run is created for backwards-compatible service use and tests.
        """
        provider_settings = get_provider_settings()
        enabled_providers = get_enabled_providers()

        if run is not None:
            provider_name = run.provider
        else:
            provider_name = provider_name or provider_settings.default_provider

        if provider_name not in enabled_providers:
            raise ValueError(
                "The selected AI provider is disabled or unavailable."
            )

        now = timezone.now()
        if run is None:
            run = ResearchRun.objects.create(
                provider=provider_name,
                session=session,
                depth=session.depth,
                status=ResearchRun.Status.RUNNING,
                stage=ResearchRun.Stage.PLANNING,
                stage_message="Planning your research...",
                started_at=now,
                last_activity_at=now,
            )
        else:
            run.status = ResearchRun.Status.RUNNING
            run.stage = ResearchRun.Stage.PLANNING
            run.stage_message = "Planning your research..."
            run.started_at = run.started_at or now
            run.last_activity_at = now
            run.error_message = ""
            run.completed_at = None
            run.save(
                update_fields=[
                    "status",
                    "stage",
                    "stage_message",
                    "started_at",
                    "last_activity_at",
                    "error_message",
                    "completed_at",
                ]
            )

        logger.info("Starting research run %s", run.pk)
        session.status = session.Status.RESEARCHING
        session.save(update_fields=["status", "updated_at"])

        try:
            self._update_stage(
                run,
                ResearchRun.Stage.PLANNING,
                "Planning research angles...",
            )

            self._update_stage(
                run,
                ResearchRun.Stage.SEARCHING,
                "Searching for relevant information...",
            )

            web_service = WebResearchService()
            items = web_service.collect_for_session(
                session=session,
                run=run,
            )

            self._update_stage(
                run,
                ResearchRun.Stage.COLLECTING,
                "Collecting and organizing research evidence...",
            )
            run.result_count = len(items)
            run.save(update_fields=["result_count", "last_activity_at"])

            self._update_stage(
                run,
                ResearchRun.Stage.ANALYZING,
                "Analyzing the research evidence...",
            )
            analyzer = ResearchAnalyzer(provider_name=run.provider, research_run=run)
            analysis = analyzer.analyze(session=session, items=items)

            self._update_stage(
                run,
                ResearchRun.Stage.BUILDING,
                "Preparing your research findings...",
            )

            with transaction.atomic():
                session.summary = analysis["summary"]
                item_by_id = {item.pk: item for item in items}

                for finding in analysis["findings"]:
                    evidence_item_ids = finding.get("evidence_item_ids", [])
                    if (
                        not isinstance(evidence_item_ids, list)
                        or not evidence_item_ids
                        or any(
                            not isinstance(item_id, int)
                            or isinstance(item_id, bool)
                            or item_id not in item_by_id
                            for item_id in evidence_item_ids
                        )
                    ):
                        raise ValueError(
                            "A research finding must link to supporting evidence "
                            "from this run."
                        )

                    supporting_items = list({
                        item_id: item_by_id[item_id]
                        for item_id in evidence_item_ids
                    }.values())

                    saved_finding = ResearchFinding.objects.create(
                        session=session,
                        run=run,
                        research_item=(
                            supporting_items[0] if supporting_items else None
                        ),
                        finding_type=finding["finding_type"],
                        topic=finding.get("topic", ""),
                        finding=finding["finding"],
                        audience=finding.get("audience", ""),
                        why_it_matters=finding.get("why_it_matters", ""),
                        limitations=finding.get("limitations", ""),
                        related_questions=finding.get("related_questions", []),
                        content_opportunities=finding.get(
                            "content_opportunities", []
                        ),
                        evidence=finding.get("evidence", ""),
                        confidence=finding["confidence"],
                        importance=finding["importance"],
                    )
                    saved_finding.supporting_items.set(supporting_items)

                completed_at = timezone.now()
                run.status = ResearchRun.Status.COMPLETED
                run.stage = ResearchRun.Stage.COMPLETED
                run.stage_message = "Research complete."
                run.completed_at = completed_at
                run.last_activity_at = completed_at
                run.save(
                    update_fields=[
                        "search_count",
                        "result_count",
                        "status",
                        "stage",
                        "stage_message",
                        "completed_at",
                        "last_activity_at",
                    ]
                )

                session.status = session.Status.COMPLETED
                session.save(
                    update_fields=["summary", "status", "updated_at"]
                )

            return run

        except Exception as exc:
            logger.exception("Research run %s failed", run.pk)
            failed_at = timezone.now()
            run.status = ResearchRun.Status.FAILED
            run.stage = ResearchRun.Stage.FAILED
            run.stage_message = "Research failed."
            run.error_message = get_user_friendly_error(exc)
            run.completed_at = failed_at
            run.last_activity_at = failed_at
            run.save(
                update_fields=[
                    "search_count",
                    "result_count",
                    "status",
                    "stage",
                    "stage_message",
                    "error_message",
                    "completed_at",
                    "last_activity_at",
                ]
            )

            session.status = session.Status.FAILED
            session.save(update_fields=["status", "updated_at"])
            raise
