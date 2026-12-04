from django.db import transaction
from django.utils import timezone

from research.models import ResearchFinding, ResearchRun
from research.services.analyzer import ResearchAnalyzer
from research.services.web import WebResearchService
from ai_providers.factory import (
    get_enabled_providers,
    get_provider_settings,
)
from google.genai import errors as gemini_errors
import logging

logger = logging.getLogger(__name__)

def get_user_friendly_error(exc):
    status_code = getattr(exc, "status_code", None)

    if status_code is None:
        status_code = getattr(exc, "code", None)

    message = str(exc).lower()

    if status_code == 503 or "503" in message:
        return (
            "The selected AI provider is temporarily unavailable. "
            "Please wait a moment and try again."
        )

    if status_code == 429 or "429" in message or "resource_exhausted" in message:
        return (
            "The selected AI provider is receiving too many requests "
            "or has reached a usage limit. Please try again later."
        )

    if isinstance(exc, gemini_errors.ClientError):
        if status_code in (401, 403):
            return (
                "The AI provider could not authorize this request. "
                "Please check the provider configuration."
            )

    if "api_key" in message and (
        "not configured" in message or "missing" in message
    ):
        return (
            "The selected AI provider is not configured correctly. "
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
        run.save(
            update_fields=[
                "stage",
                "stage_message",
            ]
        )

    def execute(self, session, provider_name=None):
        provider_settings = get_provider_settings()
        enabled_providers = get_enabled_providers()

        provider_name = (
            provider_name or provider_settings.default_provider
        )

        if provider_name not in enabled_providers:
            raise ValueError(
                "The selected AI provider is disabled or unavailable."
            )

        run = ResearchRun.objects.create(
            provider=provider_name,
            session=session,
            depth=session.depth,
            status=ResearchRun.Status.RUNNING,
            stage=ResearchRun.Stage.PLANNING,
            stage_message="Planning your research...",
            started_at=timezone.now(),
        )
        logger.info("Starting research run %s", run.pk)
        session.status = session.Status.RESEARCHING
        session.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        try:

            # -------------------------------------------------
            # 1. PLANNING
            # -------------------------------------------------

            self._update_stage(
                run,
                ResearchRun.Stage.PLANNING,
                "Planning research angles...",
            )


            # -------------------------------------------------
            # 2. SEARCHING / COLLECTING
            # -------------------------------------------------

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

            run.save(
                update_fields=[
                    "result_count",
                ]
            )


            # -------------------------------------------------
            # 3. ANALYZING
            # -------------------------------------------------

            self._update_stage(
                run,
                ResearchRun.Stage.ANALYZING,
                "Analyzing the research evidence...",
            )

            analyzer = ResearchAnalyzer(
                provider_name=run.provider,
            )

            analysis = analyzer.analyze(
                session=session,
                items=items,
            )


            # -------------------------------------------------
            # 4. BUILDING INTELLIGENCE
            # -------------------------------------------------

            self._update_stage(
                run,
                ResearchRun.Stage.BUILDING,
                "Building research intelligence...",
            )


            with transaction.atomic():
                session.summary = analysis["summary"]
    
                item_by_id = {
                    item.pk: item
                    for item in items
                }
    
                for finding in analysis["findings"]:
                    evidence_item_ids = finding.get(
                        "evidence_item_ids",
                        [],
                    )
    
                    supporting_items = [
                        item_by_id[item_id]
                        for item_id in evidence_item_ids
                        if item_id in item_by_id
                    ]
    
                    saved_finding = ResearchFinding.objects.create(
                        session=session,
                        run=run,
                        research_item=(
                            supporting_items[0]
                            if supporting_items
                            else None
                        ),
                        finding_type=finding["finding_type"],
                        topic=finding.get("topic", ""),
                        finding=finding["finding"],
                        audience=finding.get("audience", ""),
                        why_it_matters=finding.get("why_it_matters", ""),
                        limitations=finding.get("limitations", ""),
                        related_questions=finding.get(
                            "related_questions",
                            [],
                        ),
                        content_opportunities=finding.get(
                            "content_opportunities",
                            [],
                        ),
                        evidence=finding.get("evidence", ""),
                        confidence=finding["confidence"],
                        importance=finding["importance"],
                    )
    
                    saved_finding.supporting_items.set(supporting_items)
    
    
                # -------------------------------------------------
                # 5. COMPLETE
                # -------------------------------------------------
    
                run.status = ResearchRun.Status.COMPLETED
    
                run.stage = ResearchRun.Stage.COMPLETED
    
                run.stage_message = "Research complete."
    
                run.completed_at = timezone.now()
    
                run.save(
                    update_fields=[
                        "search_count",
                        "result_count",
                        "status",
                        "stage",
                        "stage_message",
                        "completed_at",
                    ]
                )
    
    
                session.status = session.Status.COMPLETED
    
                session.save(
                    update_fields=[
                        "summary",
                        "status",
                        "updated_at",
                    ]
                )
    

            return run


        except Exception as exc:
            logger.exception(
                "Research run %s failed",
                run.pk,
            )

            # logger.warning("Research run %s returned no results", run.pk)

            run.status = ResearchRun.Status.FAILED
            run.stage = ResearchRun.Stage.FAILED
            run.stage_message = "Research failed."
            run.error_message = get_user_friendly_error(exc)
            run.completed_at = timezone.now()

            run.save(
                update_fields=[
                    "search_count",
                    "result_count",
                    "status",
                    "stage",
                    "stage_message",
                    "error_message",
                    "completed_at",
                ]
            )

            session.status = session.Status.FAILED
            session.save(update_fields=["status", "updated_at"])

            raise
