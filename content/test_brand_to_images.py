"""Exercise Workbeam's public views and worker bodies without live provider calls."""
import base64
import io
import json
import tempfile
import zipfile
from unittest.mock import patch

import requests
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from huey import RetryTask
from PIL import Image

from ai_providers.models import AIProviderSettings, AIUsageRecord
from brands.models import Brand, BrandKnowledge
from content.models import CarouselVisualJob, ContentDraft, ContentGenerationJob
from content.tasks import execute_carousel_visual_job, execute_content_generation
from research.models import ResearchFinding, ResearchItem, ResearchRun, ResearchSession
from research.tasks import execute_research_run


def http_json(body, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    return response


def completion(data):
    return http_json({
        "choices": [{"message": {"content": json.dumps(data)}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 6, "total_tokens": 18},
    })


def package():
    return {
        "ideas": [{
            "title": "A clearer handover", "angle": "An owner for every task",
            "audience_tension": "Missed deadlines", "why_it_stands_out": "A simple checklist",
        }],
        "package": {
            "strategy": {
                "audience_stage": "problem_aware", "primary_engagement_action": "save",
                "monetization_fit": "none", "conversion_destination": "none",
                "success_metric": "saves",
            },
            "hook": "Who owns the next step?", "caption": "Three handover checks",
            "cta": "Save this checklist", "explanation": "Clarify ownership",
            "presentation": "One step per slide",
            "carousel": [
                {"number": 1, "heading": "Task", "body": "Describe the work."},
                {"number": 2, "heading": "Owner", "body": "Name the responsible person."},
                {"number": 3, "heading": "Date", "body": "Agree a deadline."},
            ],
        },
    }


@override_settings(
    GROQ_API_KEY="test", GROQ_BASE_URL="https://groq.invalid/v1", GROQ_MODEL="test-text",
    AGENT_REACH_API_URL="https://collector.invalid/", AGENT_REACH_API_TOKEN="test",
    TAVILY_API_KEY="", GEMINI_API_KEY="test", GEMINI_IMAGE_MODEL="test-image",
    VERCEL_DEPLOYMENT=False,
)
class BrandToImagesTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="workflow-owner")
        self.client.force_login(self.owner)
        AIProviderSettings.objects.update_or_create(
            pk=1, defaults={"groq_enabled": True, "gemini_enabled": True},
        )
        self.enterContext(override_settings(
            MEDIA_ROOT=self.enterContext(tempfile.TemporaryDirectory()),
        ))
        response = self.client.post(reverse("brands:create"), {
            "name": "Handover Studio", "brand_type": Brand.BrandType.AGENCY,
            "industry": "technology", "niche": "Project handovers",
        })
        self.brand = Brand.objects.get(created_by=self.owner)
        self.assertRedirects(response, reverse("brands:detail", args=[self.brand.pk]))

    def run_research(self):
        response = self.client.post(reverse("research:create"), {
            "brand": self.brand.pk, "mode": "connected", "depth": "quick",
            "title": "Handover problems", "research_brief": "Why do teams miss deadlines?",
        })
        session = ResearchSession.objects.get(brand=self.brand, created_by=self.owner)
        detail = reverse("research:detail", args=[session.pk])
        self.assertRedirects(response, detail, fetch_redirect_response=False)
        with patch("research.views.enqueue_research_run") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(reverse("research:run", args=[session.pk]), {
                    "provider": "groq",
                })
            self.assertRedirects(response, detail, fetch_redirect_response=False)
            run = ResearchRun.objects.get(session=session)
            enqueue.assert_called_once_with(run.pk)

        def provider(url, **kwargs):
            if url == "https://collector.invalid/v1/search":
                return http_json({"results": [{
                    "title": "Team notes", "url": "https://example.org/notes",
                    "content": "Teams missed deadlines when tasks had no assigned owner.",
                }], "channel_status": {"web": "ok"}})
            if not ResearchItem.objects.exists():
                return completion({"queries": ["project handover problems"]})
            return completion({
                "summary": "Record task ownership.",
                "findings": [{
                    "finding_type": "problem", "topic": "Handover gaps",
                    "finding": "Unassigned tasks missed deadlines.",
                    "confidence": "medium", "importance": 7,
                    "evidence_item_ids": [ResearchItem.objects.get().pk],
                }],
            })

        with patch("requests.post", side_effect=provider) as post:
            execute_research_run.call_local(run.pk)
        run.refresh_from_db()
        self.assertEqual(run.status, ResearchRun.Status.COMPLETED, run.error_message)
        self.assertEqual(post.call_count, 3)
        self.assertEqual(run.tavily_request_count, 0)
        finding = ResearchFinding.objects.get(run=run)
        self.assertEqual(finding.supporting_items.get().metadata["collector"], "agent_reach")
        return finding

    def queue_content(self, finding=None):
        with patch("content.tasks.enqueue_content_generation") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(reverse("content:create"), {
                    "brand": self.brand.pk, "research_finding": finding.pk if finding else "",
                    "provider": "groq", "topic": "Better project handovers", "direction": "education",
                    "content_format": "carousel", "platform": "linkedin", "objective": "education",
                })
            self.assertEqual(response.status_code, 302)
            job = ContentGenerationJob.objects.get(owner=self.owner)
            enqueue.assert_called_once_with(job.pk)
        self.assertEqual(job.model_name, "test-text")
        self.assertEqual(job.status, ContentGenerationJob.Status.QUEUED)
        return job

    def test_brand_research_groq_retry_to_carousel_png_and_zip(self):
        voice = "Use short sentences and practical examples."
        response = self.client.post(reverse("brands:knowledge_save", args=[self.brand.pk]), {
            "knowledge_type": BrandKnowledge.KnowledgeType.VOICE, "content": voice,
        })
        self.assertEqual(response.status_code, 302)
        finding = self.run_research()
        job = self.queue_content(finding)
        dashboard = self.client.get(reverse("home"), {"brand": self.brand.pk})
        self.assertEqual(dashboard.context["content_step"]["url"],
                         reverse("content:generation_status", args=[job.pk]))
        rejected = http_json({"error": {"code": "json_validate_failed"}}, 400)
        with patch("requests.post", side_effect=[rejected, completion(package())]) as post:
            execute_content_generation.call_local(job.pk)
            execute_content_generation.call_local(job.pk)  # Duplicate delivery.
        job.refresh_from_db()
        self.assertEqual(job.status, ContentGenerationJob.Status.COMPLETED, job.error_message)
        first, retry = [call.kwargs["json"] for call in post.call_args_list]
        self.assertEqual(first["response_format"], {"type": "json_object"})
        self.assertEqual(retry, {k: v for k, v in first.items() if k != "response_format"})
        prompt = first["messages"][0]["content"]
        for value in (voice, self.brand.name, finding.finding, "https://example.org/notes"):
            self.assertIn(value, prompt)
        draft = ContentDraft.objects.get(owner=self.owner, brand=self.brand)
        self.assertEqual(job.draft_id, draft.pk)
        self.assertEqual(draft.research_sources.get().finding_id, finding.pk)
        poll = self.client.get(reverse("content:generation_poll", args=[job.pk])).json()
        self.assertEqual(poll["redirect_url"], reverse("content:detail", args=[draft.pk]))
        self.assertEqual(self.client.get(poll["redirect_url"]).status_code, 200)
        self.assertEqual(AIUsageRecord.objects.filter(
            content_generation_job_id_snapshot=str(job.pk), provider="groq",
        ).count(), 1)
        dashboard = self.client.get(reverse("home"), {"brand": self.brand.pk})
        self.assertFalse(dashboard.context["visual_summary"]["current_visuals"])
        self.assertEqual(dashboard.context["latest_draft"], draft)
        self.generate_and_export(draft)
        dashboard = self.client.get(reverse("home"), {"brand": self.brand.pk})
        self.assertTrue(dashboard.context["visual_summary"]["current_visuals"])
        self.assertEqual(dashboard.context["visual_summary"]["recorded_ready"], 3)
        from docx import Document
        response = self.client.get(dashboard.context["visual_summary"]["document_url"])
        self.assertEqual(response.status_code, 200)
        text = "\n".join(p.text for p in Document(io.BytesIO(response.content)).paragraphs)
        self.assertIn(self.brand.name, text)
        self.assertIn("https://example.org/notes", text)
        self.assertIn("Name the responsible person.", text)

    def generate_and_export(self, draft):
        with patch("content.tasks.enqueue_carousel_visual_job") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(reverse("content:generate_visuals", args=[draft.pk]), {
                    "provider": "gemini", "slides": ["1", "2", "3"], "art_direction": "editorial",
                })
            self.assertRedirects(response, reverse("content:detail", args=[draft.pk]))
            job = CarouselVisualJob.objects.get(owner=self.owner, draft=draft)
            enqueue.assert_called_once_with(job.pk)
        source = io.BytesIO()
        Image.new("RGB", (320, 400), "navy").save(source, format="PNG")
        with patch("ai_providers.services.genai.Client") as client:
            create = client.return_value.interactions.create
            create.return_value.output_image.data = base64.b64encode(source.getvalue()).decode()
            execute_carousel_visual_job.call_local(job.pk)
            execute_carousel_visual_job.call_local(job.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, CarouselVisualJob.Status.COMPLETED, job.error_message)
        self.assertEqual(create.call_count, 3)
        for call in create.call_args_list:
            self.assertEqual(call.kwargs["model"], "test-image")
            self.assertIn(self.brand.name, call.kwargs["input"])
        self.assertEqual(AIUsageRecord.objects.filter(
            provider="gemini", brand_id_snapshot=str(self.brand.pk),
            content_draft_id_snapshot=str(draft.pk), carousel_visual_job_id_snapshot=str(job.pk),
        ).count(), 3)
        poll = self.client.get(reverse("content:visual_job_poll", args=[job.pk])).json()
        self.assertTrue(poll["terminal"])
        self.assertEqual(poll["status"], CarouselVisualJob.Status.COMPLETED)
        self.assertEqual(draft.carousel_assets.filter(is_stale=False).count(), 3)
        studio = self.client.get(reverse("content:visual_studio", args=[draft.pk]))
        self.assertEqual(studio.status_code, 200)
        response = self.client.get(reverse("content:export_visuals", args=[draft.pk]))
        self.assertEqual(response["Content-Type"], "application/zip")
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(archive.namelist(), [f"slide-{i:02d}.png" for i in range(1, 4)])
            for i, filename in enumerate(archive.namelist(), start=1):
                data = archive.read(filename)
                single = self.client.get(reverse("content:download_visual", args=[draft.pk, i]))
                self.assertEqual(single.content, data)
                with Image.open(io.BytesIO(data)) as slide:
                    slide.load()
                    self.assertEqual(slide.format, "PNG")
                    self.assertEqual(slide.size, (1080, 1350))

    def test_wrapped_transient_errors_stop_after_three_attempts(self):
        job = self.queue_content()
        with patch("requests.post", side_effect=[http_json({}, code) for code in (429, 503, 503)]) as post:
            for attempt in (1, 2):
                with self.assertRaises(RetryTask):
                    execute_content_generation.call_local(job.pk)
                job.refresh_from_db()
                self.assertEqual(job.status, ContentGenerationJob.Status.QUEUED)
                self.assertEqual(job.attempt_count, attempt)
            execute_content_generation.call_local(job.pk)
            execute_content_generation.call_local(job.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, ContentGenerationJob.Status.FAILED)
        self.assertEqual(post.call_count, 3)
        self.assertFalse(ContentDraft.objects.exists())

    def test_unrelated_bad_request_is_terminal(self):
        job = self.queue_content()
        with patch("requests.post", return_value=http_json({"error": {"code": "bad_request"}}, 400)) as post:
            execute_content_generation.call_local(job.pk)
        post.assert_called_once()
        job.refresh_from_db()
        self.assertEqual(job.status, ContentGenerationJob.Status.FAILED)
        self.assertIsNone(job.draft_id)

    def test_invalid_package_after_json_retry_never_becomes_a_draft(self):
        job = self.queue_content()
        rejected = http_json({"error": {"code": "json_validate_failed"}}, 400)
        with patch("requests.post", side_effect=[rejected, completion({"ideas": []})]) as post:
            execute_content_generation.call_local(job.pk)
        job.refresh_from_db()
        self.assertEqual(post.call_count, 2)
        self.assertEqual(job.status, ContentGenerationJob.Status.FAILED)
        poll = self.client.get(reverse("content:generation_poll", args=[job.pk])).json()
        self.assertIsNone(poll["redirect_url"])
        self.assertFalse(ContentDraft.objects.exists())
