from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch

from content.models import ContentGenerationJob


User = get_user_model()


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
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("content:create"), data)
        self.assertEqual(response.status_code, 302)
        job = ContentGenerationJob.objects.get(owner=self.owner)
        self.assertEqual(job.status, ContentGenerationJob.Status.QUEUED)
        self.assertEqual(job.payload["brief"]["topic"], data["topic"])
        enqueue.assert_called_once_with(job.pk)
        self.assertEqual(response.url, reverse("content:generation_status", args=[job.pk]))
