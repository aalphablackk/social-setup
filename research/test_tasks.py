from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from huey import RetryTask

from research.models import ResearchRun, ResearchSession
from research.tasks import (
    execute_research_run,
    recover_stale_research_runs,
)


User = get_user_model()


class ResearchTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="research_task_user",
            password="test-password",
        )
        self.session = ResearchSession.objects.create(
            created_by=self.user,
            title="Background research",
            research_brief="Understand customer needs.",
            status=ResearchSession.Status.RESEARCHING,
        )
        self.run = ResearchRun.objects.create(
            session=self.session,
            provider="gemini",
            depth=ResearchSession.Depth.QUICK,
            status=ResearchRun.Status.PENDING,
            stage=ResearchRun.Stage.PLANNING,
        )

    @patch("research.tasks.ResearchRunService.execute")
    def test_worker_loads_the_saved_run_and_records_attempt(self, execute_mock):
        result = execute_research_run.call_local(self.run.pk)

        self.run.refresh_from_db()
        self.assertEqual(result, self.run.pk)
        self.assertEqual(self.run.status, ResearchRun.Status.RUNNING)
        self.assertEqual(self.run.attempt_count, 1)
        execute_mock.assert_called_once_with(
            session=self.session,
            provider_name="gemini",
            run=self.run,
        )

    @patch("research.tasks.ResearchRunService.execute")
    def test_temporary_failure_is_retried(self, execute_mock):
        execute_mock.side_effect = ConnectionError("Temporary connection issue")

        with self.assertRaises(RetryTask):
            execute_research_run.call_local(self.run.pk)

        self.run.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(self.run.status, ResearchRun.Status.PENDING)
        self.assertEqual(self.run.attempt_count, 1)
        self.assertIn("try again shortly", self.run.stage_message.lower())
        self.assertEqual(
            self.session.status,
            ResearchSession.Status.RESEARCHING,
        )

    @patch("research.tasks.ResearchRunService.execute")
    def test_permanent_failure_is_not_retried(self, execute_mock):
        execute_mock.side_effect = ValueError("Invalid research response")

        with self.assertRaisesMessage(
            ValueError,
            "Invalid research response",
        ):
            execute_research_run.call_local(self.run.pk)

        self.run.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(self.run.status, ResearchRun.Status.FAILED)
        self.assertEqual(self.run.attempt_count, 1)
        self.assertEqual(self.session.status, ResearchSession.Status.FAILED)

    @patch("research.tasks.enqueue_research_run")
    def test_stale_run_is_reset_and_queued_again(self, enqueue_mock):
        old_time = timezone.now() - timedelta(hours=2)
        self.run.status = ResearchRun.Status.RUNNING
        self.run.started_at = old_time
        self.run.last_activity_at = old_time
        self.run.save(
            update_fields=["status", "started_at", "last_activity_at"]
        )

        with self.captureOnCommitCallbacks(execute=True):
            recovered = recover_stale_research_runs.call_local()

        self.run.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(recovered, 1)
        self.assertEqual(self.run.status, ResearchRun.Status.PENDING)
        self.assertEqual(
            self.session.status,
            ResearchSession.Status.RESEARCHING,
        )
        enqueue_mock.assert_called_once_with(self.run.pk)

    @patch("research.tasks.enqueue_research_run")
    def test_old_pending_run_without_worker_is_requeued(self, enqueue_mock):
        old_time = timezone.now() - timedelta(minutes=30)
        self.run.last_activity_at = old_time
        self.run.save(update_fields=["last_activity_at"])

        with self.captureOnCommitCallbacks(execute=True):
            recovered = recover_stale_research_runs.call_local()

        self.run.refresh_from_db()
        self.assertEqual(recovered, 1)
        self.assertEqual(self.run.status, ResearchRun.Status.PENDING)
        enqueue_mock.assert_called_once_with(self.run.pk)

    @patch("research.tasks.enqueue_research_run")
    def test_recent_run_is_not_recovered(self, enqueue_mock):
        self.run.status = ResearchRun.Status.RUNNING
        self.run.started_at = timezone.now()
        self.run.last_activity_at = timezone.now()
        self.run.save(
            update_fields=["status", "started_at", "last_activity_at"]
        )

        recovered = recover_stale_research_runs.call_local()

        self.assertEqual(recovered, 0)
        enqueue_mock.assert_not_called()
