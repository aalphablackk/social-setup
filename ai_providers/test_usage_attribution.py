from django.test import TestCase

from ai_providers.models import AIUsageRecord
from ai_providers.services import _record_image_usage, _record_usage


class AIUsageAttributionTests(TestCase):
    def test_text_usage_keeps_owner_brand_and_job_snapshots(self):
        _record_usage(
            provider="openai",
            model="test-text-model",
            task_type="content_package",
            research_run=None,
            usage={
                "input_tokens": 120,
                "output_tokens": 40,
                "total_tokens": 160,
                "input_tokens_details": {"cached_tokens": 0},
            },
            usage_context={
                "user_id": 12,
                "brand_id": 34,
                "content_generation_job_id": 56,
            },
        )
        record = AIUsageRecord.objects.get()
        self.assertEqual(record.usage_kind, AIUsageRecord.UsageKind.TEXT)
        self.assertEqual(record.user_id_snapshot, "12")
        self.assertEqual(record.brand_id_snapshot, "34")
        self.assertEqual(record.content_generation_job_id_snapshot, "56")
        self.assertEqual(record.total_tokens, 160)
        self.assertIsNone(record.image_count)

    def test_image_usage_records_one_request_and_unknown_cost(self):
        _record_image_usage(
            provider="gemini",
            model="test-image-model",
            task_type="carousel_visuals",
            usage_context={
                "user_id": 12,
                "brand_id": 34,
                "content_draft_id": 78,
                "carousel_visual_job_id": 90,
            },
        )
        record = AIUsageRecord.objects.get()
        self.assertEqual(record.usage_kind, AIUsageRecord.UsageKind.IMAGE)
        self.assertEqual(record.image_count, 1)
        self.assertEqual(record.user_id_snapshot, "12")
        self.assertEqual(record.brand_id_snapshot, "34")
        self.assertEqual(record.content_draft_id_snapshot, "78")
        self.assertEqual(record.carousel_visual_job_id_snapshot, "90")
        self.assertIsNone(record.estimated_cost_usd)
        self.assertIsNone(record.total_tokens)
