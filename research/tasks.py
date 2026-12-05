import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from huey import RetryTask, crontab

from research.models import ResearchRun, ResearchSession
from research.queue import huey
from research.services.run import ResearchRunService, get_user_friendly_error


logger = logging.getLogger(__name__)

MAX_RESEARCH_ATTEMPTS = 3
STALE_RUN_AFTER = timedelta(minutes=60)
STALE_PENDING_AFTER = timedelta(minutes=15)


def is_retryable_research_error(exc):
    """Return True only for errors that may clear without user action."""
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

    if status_code in (408, 425, 429, 500, 502, 503, 504):
        return True

    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True

    error_name = type(exc).__name__.lower()
    message = str(exc).lower()
    return (
        any(
            marker in error_name
            for marker in (
                "timeout",
                "connection",
                "connecterror",
                "servererror",
                "ratelimit",
                "temporarilyunavailable",
            )
        )
        or any(
            marker in message
            for marker in ("resource_exhausted", "temporarily unavailable")
        )
    )


@huey.task()
def execute_research_run(run_id):
    """
    Execute one saved run. The queue only receives the run ID; all trusted
    session, provider and ownership data is loaded again from the database.
    """
    now = timezone.now()

    with transaction.atomic():
        try:
            run = (
                ResearchRun.objects
                .select_for_update()
                .select_related("session")
                .get(pk=run_id)
            )
        except ResearchRun.DoesNotExist:
            logger.warning("Research task received unknown run ID %s", run_id)
            return None

        if run.status in (
            ResearchRun.Status.COMPLETED,
            ResearchRun.Status.FAILED,
        ):
            return run.pk

        # A duplicate queued task must not run alongside an active attempt.
        if run.status == ResearchRun.Status.RUNNING:
            return run.pk

        run.attempt_count += 1
        run.status = ResearchRun.Status.RUNNING
        run.last_activity_at = now
        run.stage_message = "Starting your research..."
        run.save(
            update_fields=[
                "attempt_count",
                "status",
                "last_activity_at",
                "stage_message",
            ]
        )
        session = run.session

    try:
        ResearchRunService().execute(
            session=session,
            provider_name=run.provider,
            run=run,
        )
    except Exception as exc:
        run.refresh_from_db()

        if (
            is_retryable_research_error(exc)
            and run.attempt_count < MAX_RESEARCH_ATTEMPTS
        ):
            retry_at = timezone.now()
            run.status = ResearchRun.Status.PENDING
            run.stage = ResearchRun.Stage.PLANNING
            run.stage_message = (
                "A service is temporarily unavailable. "
                "Workbeam will try again shortly."
            )
            run.error_message = ""
            run.last_activity_at = retry_at
            run.save(
                update_fields=[
                    "status",
                    "stage",
                    "stage_message",
                    "error_message",
                    "last_activity_at",
                ]
            )
            ResearchSession.objects.filter(
                pk=run.session_id
            ).update(status=ResearchSession.Status.RESEARCHING)

            logger.warning(
                "Research run %s will retry after temporary failure "
                "(attempt %s of %s).",
                run.pk,
                run.attempt_count,
                MAX_RESEARCH_ATTEMPTS,
            )
            raise RetryTask(delay=30 * run.attempt_count)

        # The run service normally saves failures. This also covers errors
        # raised before its main execution block.
        if run.status != ResearchRun.Status.FAILED:
            failed_at = timezone.now()
            run.status = ResearchRun.Status.FAILED
            run.stage = ResearchRun.Stage.FAILED
            run.stage_message = "Research failed."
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

        raise

    return run.pk


def enqueue_research_run(run_id):
    """Queue a run and save the queue ID for support and troubleshooting."""
    result = execute_research_run(run_id)
    ResearchRun.objects.filter(pk=run_id).update(task_id=result.id)
    return result


@huey.periodic_task(crontab(minute="*/5"))
def recover_stale_research_runs():
    """
    Recover runs that were interrupted or never reached a worker.

    A pending run with no recent activity may have been saved just before
    the web process stopped, before it could add the task to the queue.
    A running run with no recent activity may have been interrupted by a
    worker restart.
    """
    now = timezone.now()
    running_cutoff = now - STALE_RUN_AFTER
    pending_cutoff = now - STALE_PENDING_AFTER

    stale_running = (
        Q(status=ResearchRun.Status.RUNNING)
        & (
            Q(last_activity_at__lt=running_cutoff)
            | Q(last_activity_at__isnull=True, started_at__lt=running_cutoff)
        )
    )
    stale_pending = (
        Q(status=ResearchRun.Status.PENDING)
        & (
            Q(last_activity_at__lt=pending_cutoff)
            | Q(last_activity_at__isnull=True, created_at__lt=pending_cutoff)
        )
    )
    run_ids = list(
        ResearchRun.objects.filter(stale_running | stale_pending)
        .values_list("pk", flat=True)
    )

    recovered = 0
    for run_id in run_ids:
        with transaction.atomic():
            run = (
                ResearchRun.objects
                .select_for_update()
                .select_related("session")
                .filter(pk=run_id)
                .first()
            )
            if run is None:
                continue

            if run.status == ResearchRun.Status.PENDING:
                last_activity = run.last_activity_at or run.created_at
                if last_activity >= pending_cutoff:
                    continue

                run.stage_message = (
                    "Research is waiting. Workbeam is sending it to the worker again."
                )
                run.last_activity_at = now
                run.save(
                    update_fields=["stage_message", "last_activity_at"]
                )
                run.session.status = ResearchSession.Status.RESEARCHING
                run.session.save(update_fields=["status", "updated_at"])
                transaction.on_commit(
                    lambda queued_run_id=run.pk: enqueue_research_run(
                        queued_run_id
                    )
                )
                recovered += 1
                continue

            if run.status != ResearchRun.Status.RUNNING:
                continue

            last_activity = run.last_activity_at or run.started_at
            if last_activity and last_activity >= running_cutoff:
                continue

            if run.attempt_count < MAX_RESEARCH_ATTEMPTS:
                run.status = ResearchRun.Status.PENDING
                run.stage = ResearchRun.Stage.PLANNING
                run.stage_message = (
                    "Research stopped unexpectedly. Workbeam is restarting it."
                )
                run.error_message = ""
                run.last_activity_at = now
                run.save(
                    update_fields=[
                        "status",
                        "stage",
                        "stage_message",
                        "error_message",
                        "last_activity_at",
                    ]
                )
                run.session.status = ResearchSession.Status.RESEARCHING
                run.session.save(update_fields=["status", "updated_at"])
                transaction.on_commit(
                    lambda queued_run_id=run.pk: enqueue_research_run(
                        queued_run_id
                    )
                )
                recovered += 1
            else:
                failed_at = timezone.now()
                run.status = ResearchRun.Status.FAILED
                run.stage = ResearchRun.Stage.FAILED
                run.stage_message = "Research stopped before it could finish."
                run.error_message = (
                    "Research stopped unexpectedly. Please start it again."
                )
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
                run.session.status = ResearchSession.Status.FAILED
                run.session.save(update_fields=["status", "updated_at"])

    if recovered:
        logger.info("Recovered %s interrupted research run(s).", recovered)
    return recovered
