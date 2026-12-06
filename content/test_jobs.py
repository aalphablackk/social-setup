from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch

from content.models import ContentGenerationJob


User = get_user_model()


@override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="test-gemini-model")
class ContentGenerationJobViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="job-owner", password="pass12345")
        self.other = User.objects.create_user(username="job-other", password="pass12345")
        self.job = ContentGenerationJob.objects.create(
            owner=self.owner,
            payload={"brief": {"topic": "AI", "objective": "education"}},
            last_activity_at=timezone.now(),
        )

    def test_status_page_is_owner_scoped(self):
        self.client.login(username="job-other", password="pass12345")
        response = self.client.get(reverse("content:generation_status", args=[self.job.pk]))
        self.assertEqual(response.status_code, 404)

    def test_poll_endpoint_is_owner_scoped(self):
        self.client.login(username="job-other", password="pass12345")
        response = self.client.get(reverse("content:generation_poll", args=[self.job.pk]))
        self.assertEqual(response.status_code, 404)

    def test_poll_reports_queued_state_without_exposing_payload(self):
        self.client.login(username="job-owner", password="pass12345")
        response = self.client.get(reverse("content:generation_poll", args=[self.job.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], ContentGenerationJob.Status.QUEUED)
        self.assertNotIn("payload", response.json())
        self.assertEqual(response["Cache-Control"], "no-store")

    @patch("content.job_views._enqueue")
    def test_create_persists_job_and_enqueues_after_commit(self, enqueue):
        self.client.login(username="job-owner", password="pass12345")
        data = {
            "topic": "Practical AI for small businesses",
            "provider": "gemini",
            "direction": "Education",
            "brief": "Focus on useful workflows.",
            "objective": "education",
            "platform": "linkedin",
            "content_format": "both",
            "tone": "Practical",
            "audience": "Small business owners",
            "recognition_goal": "Useful AI educator",
            "brand": "",
            "research_finding": "",
        }
        existing_job_ids = set(
            ContentGenerationJob.objects.filter(owner=self.owner).values_list("pk", flat=True)
        )
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("content:create"), data)
        self.assertEqual(response.status_code, 302)

        created_jobs = ContentGenerationJob.objects.filter(owner=self.owner).exclude(
            pk__in=existing_job_ids
        )
        self.assertEqual(created_jobs.count(), 1, "The request must create exactly one new job.")
        job = created_jobs.get()
        self.assertEqual(job.status, ContentGenerationJob.Status.QUEUED)
        self.assertEqual(job.payload["brief"]["topic"], data["topic"])
        self.assertEqual(job.provider_name, "gemini")
        self.assertEqual(job.model_name, "test-gemini-model")
        enqueue.assert_called_once_with(job.pk)
        self.assertEqual(response.url, reverse("content:generation_status", args=[job.pk]))
