import io
import tempfile
import zipfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from PIL import Image

from content.models import ContentDraft, CarouselVisualJob, CarouselSlideAsset, carousel_asset_upload_to
from ai_providers.models import AIProviderSettings
from content.services.visuals import (
    build_slide_prompt,
    compose_carousel_slide,
)
from content.tasks import execute_carousel_visual_job, recover_stale_carousel_visual_jobs
from content.views import _create_editable_copy


User = get_user_model()


def sample_png(width=320, height=400):
    image = Image.new("RGB", (width, height), (80, 110, 140))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def sample_draft(owner, *, status=ContentDraft.Status.DRAFT):
    return ContentDraft.objects.create(
        owner=owner,
        title="Practical AI ideas",
        topic="Practical AI",
        platform="linkedin",
        status=status,
        package={
            "hook": "Make AI useful in your daily work",
            "carousel": [
                {"number": 1, "heading": "Make AI useful in your daily work", "body": "Start with one task you repeat every week.", "visual_direction": "A calm editorial desk scene."},
                {"number": 2, "heading": "Find the repeated task", "body": "Look for work that follows the same steps each time.", "visual_direction": "A clear workflow scene."},
                {"number": 3, "heading": "Keep a human review", "body": "Check the result before you rely on it.", "visual_direction": "A person reviewing a result."},
            ],
            "caption": "A practical caption.",
        },
    )


class CarouselVisualPromptAndCompositionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="visual-prompt", password="pass12345")
        self.draft = sample_draft(self.user)

    def test_prompt_uses_one_shared_art_direction_and_forbids_generated_text(self):
        slide = self.draft.package["carousel"][0]
        prompt = build_slide_prompt(
            draft=self.draft,
            slide=slide,
            slide_number=1,
            art_direction="editorial",
        )
        self.assertIn("premium editorial photography", prompt)
        self.assertIn("coherent across the complete carousel", prompt)
        self.assertIn("do not render words, letters, numbers, captions, typography", prompt)
        self.assertIn("Make AI useful in your daily work", prompt)

    def test_composition_centers_heading_and_body_as_one_text_block(self):
        slide = self.draft.package["carousel"][0]
        rendered = compose_carousel_slide(
            sample_png(), draft=self.draft, slide=slide,
            slide_number=1, slide_count=3, art_direction="editorial",
        )
        with Image.open(io.BytesIO(rendered)).convert("RGB") as image:
            pixels = image.load()
            xs = []
            for y in range(430, 1200):
                for x in range(1080):
                    red, green, blue = pixels[x, y]
                    if red > 225 and green > 220 and blue > 210:
                        xs.append(x)
            self.assertTrue(xs, "Expected visible centered slide typography.")
            center = (min(xs) + max(xs)) / 2
            self.assertAlmostEqual(center, 540, delta=70)

    def test_composition_outputs_vertical_png_with_exact_canvas_dimensions(self):
        slide = self.draft.package["carousel"][0]
        rendered = compose_carousel_slide(
            sample_png(),
            draft=self.draft,
            slide=slide,
            slide_number=1,
            slide_count=3,
        )
        with Image.open(io.BytesIO(rendered)) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (1080, 1350))

    def test_composition_does_not_burn_slide_counter_brand_or_platform_labels(self):
        slide = self.draft.package["carousel"][0]
        first = compose_carousel_slide(
            sample_png(), draft=self.draft, slide=slide,
            slide_number=1, slide_count=7, art_direction="editorial",
        )
        another_position = compose_carousel_slide(
            sample_png(), draft=self.draft, slide=slide,
            slide_number=4, slide_count=9, art_direction="editorial",
        )
        # Navigation belongs in the Visual Studio UI, not in the exported artwork.
        self.assertEqual(first, another_position)

    def test_upload_path_preserves_a_safe_asset_label(self):
        asset = CarouselSlideAsset(draft=self.draft, slide_number=1)
        path = carousel_asset_upload_to(asset, "../../slide-01-composed.png")
        self.assertIn("/slide-1/slide-01-composed-", path)
        self.assertTrue(path.endswith(".png"))
        self.assertNotIn("..", path)

    def test_prompt_reserves_clean_lower_typography_space_and_message_led_visuals(self):
        prompt = build_slide_prompt(
            draft=self.draft,
            slide=self.draft.package["carousel"][0],
            slide_number=1,
            art_direction="editorial",
        )
        self.assertIn("upper 65 percent", prompt)
        self.assertIn("lower 35 percent", prompt)
        self.assertIn("visually reinforce that exact message", prompt)
        self.assertIn("Do not add thought bubbles", prompt)

    def test_unreadable_provider_image_is_rejected(self):
        slide = self.draft.package["carousel"][0]
        with self.assertRaises(ValueError):
            compose_carousel_slide(
                b"not an image",
                draft=self.draft,
                slide=slide,
                slide_number=1,
                slide_count=3,
            )


    def test_prompt_keeps_artwork_rules_when_context_is_long(self):
        self.draft.topic = "T" * 1000
        slide = {"heading": "H" * 1000, "body": "B" * 1000, "visual_direction": "V" * 1000}
        prompt = build_slide_prompt(
            draft=self.draft, slide=slide, slide_number=1, art_direction="bold",
        )
        self.assertLessEqual(len(prompt), 2048)
        self.assertIn("Even if the suggested scene requests text", prompt)
        self.assertIn("ARTWORK ONLY", prompt)


class CarouselVisualModelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="visual-owner", password="pass12345")
        self.other = User.objects.create_user(username="visual-other", password="pass12345")
        self.draft = sample_draft(self.owner)

    def test_visual_job_rejects_another_users_draft(self):
        job = CarouselVisualJob(
            owner=self.other,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-image-model",
            slide_numbers=[1],
        )
        with self.assertRaises(ValidationError):
            job.full_clean()

    def test_visual_job_rejects_invalid_slide_numbers(self):
        job = CarouselVisualJob(
            owner=self.owner,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-image-model",
            slide_numbers=[4],
        )
        with self.assertRaises(ValidationError):
            job.full_clean()

    def test_slide_asset_rejects_nonexistent_slide(self):
        asset = CarouselSlideAsset(draft=self.draft, slide_number=4)
        with self.assertRaises(ValidationError):
            asset.full_clean()


@override_settings(GEMINI_API_KEY="test-key", GEMINI_IMAGE_MODEL="test-gemini-image")
class CarouselVisualViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="visual-view-owner", password="pass12345")
        self.other = User.objects.create_user(username="visual-view-other", password="pass12345")
        self.draft = sample_draft(self.owner)
        self.client.login(username="visual-view-owner", password="pass12345")

    @patch("content.tasks.enqueue_carousel_visual_job")
    def test_generation_queues_only_selected_slides_with_provider_snapshot(self, enqueue):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse("content:generate_visuals", args=[self.draft.pk]),
                {
                    "slides": ["1", "3"],
                    "provider": "gemini",
                    "art_direction": "bold",
                },
            )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        job = CarouselVisualJob.objects.get(draft=self.draft)
        self.assertEqual(job.slide_numbers, [1, 3])
        self.assertEqual(job.provider_name, "gemini")
        self.assertEqual(job.model_name, "test-gemini-image")
        self.assertEqual(job.art_direction, "bold")
        enqueue.assert_called_once_with(job.pk)

    @patch("content.tasks.enqueue_carousel_visual_job")
    def test_approved_content_is_forked_before_visual_generation(self, enqueue):
        self.draft.status = ContentDraft.Status.APPROVED
        original_package = self.draft.package.copy()
        self.draft.save(update_fields=["status"])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse("content:generate_visuals", args=[self.draft.pk]),
                {
                    "slides": ["1"],
                    "provider": "gemini",
                    "art_direction": "editorial",
                },
            )
        new_draft = ContentDraft.objects.exclude(pk=self.draft.pk).get(owner=self.owner)
        self.assertRedirects(response, reverse("content:detail", args=[new_draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, ContentDraft.Status.APPROVED)
        self.assertEqual(self.draft.package, original_package)
        self.assertTrue(CarouselVisualJob.objects.filter(draft=new_draft).exists())
        enqueue.assert_called_once()

    def test_duplicate_visual_generation_is_blocked_while_job_is_active(self):
        CarouselVisualJob.objects.create(
            owner=self.owner,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-gemini-image",
            slide_numbers=[1],
        )
        response = self.client.post(
            reverse("content:generate_visuals", args=[self.draft.pk]),
            {"slides": ["2"], "provider": "gemini", "art_direction": "editorial"},
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.assertEqual(CarouselVisualJob.objects.filter(draft=self.draft).count(), 1)

    @override_settings(VERCEL_DEPLOYMENT=True, CLOUDINARY_MEDIA_STORAGE_ENABLED=False)
    def test_production_visual_generation_requires_durable_media_storage(self):
        response = self.client.post(
            reverse("content:generate_visuals", args=[self.draft.pk]),
            {"slides": ["1"], "provider": "gemini", "art_direction": "editorial"},
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.assertFalse(CarouselVisualJob.objects.filter(draft=self.draft).exists())

    def test_other_user_cannot_remove_another_users_slide_asset(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        self.client.logout()
        self.client.login(username="visual-view-other", password="pass12345")
        response = self.client.post(
            reverse("content:remove_visual", args=[self.draft.pk, 1])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(CarouselSlideAsset.objects.filter(pk=asset.pk).exists())

    def test_other_user_cannot_poll_visual_job(self):
        job = CarouselVisualJob.objects.create(
            owner=self.owner,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-gemini-image",
            slide_numbers=[1],
        )
        self.client.logout()
        self.client.login(username="visual-view-other", password="pass12345")
        response = self.client.get(reverse("content:visual_job_poll", args=[job.pk]))
        self.assertEqual(response.status_code, 404)

    @patch("content.views.generate_content_package")
    def test_regenerating_carousel_marks_existing_artwork_stale(self, generate):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.background_image.save("background.png", ContentFile(sample_png()), save=False)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        generate.return_value = {
            "ideas": [],
            "package": {
                "carousel": [
                    {"number": 1, "heading": "A newly generated hook", "body": "New copy."},
                ],
            },
        }
        response = self.client.post(
            reverse("content:regenerate", args=[self.draft.pk, "carousel"]),
            {"provider": "gemini"},
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        asset.refresh_from_db()
        self.assertTrue(asset.is_stale)
        self.assertEqual(asset.status, CarouselSlideAsset.Status.FAILED)
        self.assertIn("Carousel copy changed", asset.error_message)
        export = self.client.get(reverse("content:export_visuals", args=[self.draft.pk]))
        self.assertRedirects(export, reverse("content:detail", args=[self.draft.pk]))

    def test_detail_exposes_provider_model_and_per_slide_regeneration_controls(self):
        response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Carousel visuals")
        self.assertContains(response, "Image provider")
        self.assertContains(response, 'data-model="test-gemini-image"')
        self.assertContains(response, "No reliable estimate is configured for this model")
        self.assertContains(response, "Regenerate this slide")

    def test_gemini_published_image_price_is_shown_for_the_supported_default_model(self):
        with override_settings(GEMINI_IMAGE_MODEL="gemini-3.1-flash-image"):
            response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertContains(response, "about $0.067 per 1K image")
        self.assertContains(response, "$0.50 per 1M text/image input tokens")

    def test_openai_direct_image_api_rates_are_shown_when_provider_is_available(self):
        AIProviderSettings.objects.update_or_create(
            pk=1,
            defaults={
                "gemini_enabled": True,
                "openai_enabled": True,
                "default_provider": AIProviderSettings.Provider.GEMINI,
            },
        )
        with override_settings(
            OPENAI_API_KEY="openai-test-key",
            OPENAI_IMAGE_MODEL="gpt-image-2.6-flare",
        ):
            response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertContains(response, "Direct Images API Standard rates")
        self.assertContains(response, "$30 per 1M image-output tokens")
        self.assertContains(response, "$5 per 1M text-input tokens")

    def test_export_keeps_previous_image_when_last_regeneration_failed(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.FAILED,
            error_message="Regeneration failed; previous artwork retained.",
        )
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        response = self.client.get(reverse("content:export_visuals", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(archive.namelist(), ["slide-01.png"])

    def test_owner_can_replace_visual_with_valid_image(self):
        uploaded = SimpleUploadedFile(
            "replacement.png",
            sample_png(640, 800),
            content_type="image/png",
        )
        response = self.client.post(
            reverse("content:replace_visual", args=[self.draft.pk, 2]),
            {"image": uploaded},
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        asset = CarouselSlideAsset.objects.get(draft=self.draft, slide_number=2)
        self.assertEqual(asset.status, CarouselSlideAsset.Status.READY)
        self.assertEqual(asset.provider_name, "user_upload")
        self.assertEqual((asset.width, asset.height), (1080, 1350))
        self.assertTrue(asset.background_image)
        self.assertFalse(asset.is_stale)
        self.assertTrue(asset.image.name.endswith(".png"))

    def test_failed_replacement_save_preserves_previous_image_files(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=2,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.background_image.save("background.png", ContentFile(sample_png()), save=False)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        old_image = asset.image.name
        old_background = asset.background_image.name
        storage = asset.image.storage
        uploaded = SimpleUploadedFile(
            "new.png",
            sample_png(640, 800),
            content_type="image/png",
        )
        with patch(
            "content.visual_views.CarouselSlideAsset.save",
            side_effect=RuntimeError("storage metadata write failed"),
        ):
            response = self.client.post(
                reverse("content:replace_visual", args=[self.draft.pk, 2]),
                {"image": uploaded},
            )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.assertTrue(storage.exists(old_image))
        self.assertTrue(storage.exists(old_background))
        asset.refresh_from_db()
        self.assertEqual(asset.image.name, old_image)
        self.assertEqual(asset.background_image.name, old_background)

    def test_owner_can_remove_visual(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        response = self.client.post(
            reverse("content:remove_visual", args=[self.draft.pk, 1])
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.assertFalse(CarouselSlideAsset.objects.filter(pk=asset.pk).exists())

    def test_export_contains_available_slide_pngs(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        response = self.client.get(reverse("content:export_visuals", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(archive.namelist(), ["slide-01.png"])

    def test_export_reports_missing_files_without_losing_available_slides(self):
        missing = CarouselSlideAsset.objects.create(
            draft=self.draft, slide_number=1, image="missing-slide.png",
        )
        available = CarouselSlideAsset.objects.create(draft=self.draft, slide_number=2)
        available.image.save("slide.png", ContentFile(sample_png()), save=True)
        response = self.client.get(reverse("content:export_visuals", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(archive.namelist(), ["slide-02.png", "missing-slides.txt"])
            self.assertIn(b"missing from storage", archive.read("missing-slides.txt"))
            self.assertIn(b": 1", archive.read("missing-slides.txt"))
        response = self.client.get(reverse("content:download_visual", args=[self.draft.pk, missing.slide_number]))
        self.assertEqual(response.status_code, 404)

    def test_export_redirects_when_all_saved_files_are_missing(self):
        CarouselSlideAsset.objects.create(
            draft=self.draft, slide_number=1, image="missing-slide.png",
        )
        response = self.client.get(reverse("content:export_visuals", args=[self.draft.pk]), follow=True)
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.assertContains(response, "The slide files are missing.")


class CarouselVisualTaskTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.storage_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.storage_override.enable()
        self.user = User.objects.create_user(username="visual-task", password="pass12345")
        self.draft = sample_draft(self.user)
        self.job = CarouselVisualJob.objects.create(
            owner=self.user,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-image-model",
            art_direction="editorial",
            slide_numbers=[1, 2],
        )

    def tearDown(self):
        self.storage_override.disable()
        self.temp_media.cleanup()

    def test_cascading_draft_deletion_removes_source_and_composed_files(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.background_image.save("background.png", ContentFile(sample_png()), save=False)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        background_name = asset.background_image.name
        image_name = asset.image.name
        storage = asset.image.storage
        self.assertTrue(storage.exists(background_name))
        self.assertTrue(storage.exists(image_name))
        self.draft.delete()
        self.assertFalse(storage.exists(background_name))
        self.assertFalse(storage.exists(image_name))

    def test_approved_draft_fork_copies_artwork_to_an_independent_file(self):
        self.draft.status = ContentDraft.Status.APPROVED
        self.draft.save(update_fields=["status"])
        original = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            art_direction="bold",
            status=CarouselSlideAsset.Status.READY,
        )
        original.background_image.save("background.png", ContentFile(sample_png()), save=False)
        original.image.save("slide.png", ContentFile(sample_png()), save=True)
        original_name = original.image.name
        original_background_name = original.background_image.name
        copied = _create_editable_copy(self.draft)
        copied_asset = copied.carousel_assets.get(slide_number=1)
        self.assertNotEqual(copied_asset.image.name, original_name)
        self.assertNotEqual(copied_asset.background_image.name, original_background_name)
        self.assertEqual(copied_asset.art_direction, "bold")
        original.image.open("rb")
        copied_asset.image.open("rb")
        try:
            self.assertEqual(original.image.read(), copied_asset.image.read())
        finally:
            original.image.close()
            copied_asset.image.close()
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, ContentDraft.Status.APPROVED)

    def test_editing_slide_copy_refreshes_text_overlay_without_ai_generation(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.background_image.save("background.png", ContentFile(sample_png()), save=False)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        old_image_name = asset.image.name
        self.client.login(username="visual-task", password="pass12345")
        response = self.client.post(
            reverse("content:update", args=[self.draft.pk]),
            {
                "title": self.draft.title,
                "hook": "A refreshed hook",
                "caption": "A practical caption.",
                "cta": "",
                "explanation": "",
                "presentation": "",
                "claim_notes": "",
                "slide_heading_0": "A refreshed hook",
                "slide_body_0": "A new body that should appear on the exported image.",
                "slide_visual_0": "A calm editorial desk scene.",
                "slide_heading_1": "Find the repeated task",
                "slide_body_1": "Look for work that follows the same steps each time.",
                "slide_visual_1": "A clear workflow scene.",
                "slide_heading_2": "Keep a human review",
                "slide_body_2": "Check the result before you rely on it.",
                "slide_visual_2": "A person reviewing a result.",
            },
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        asset.refresh_from_db()
        self.assertNotEqual(asset.image.name, old_image_name)
        self.assertTrue(asset.background_image)
        self.assertEqual(asset.status, CarouselSlideAsset.Status.READY)
        self.assertFalse(asset.is_stale)
        self.assertEqual(asset.error_message, "")
        with Image.open(asset.image.path) as rendered:
            self.assertEqual(rendered.size, (1080, 1350))

    @patch("content.tasks.generate_composed_slide")
    def test_worker_persists_independent_slide_assets_and_completes_job(self, generate):
        generate.return_value = (
            sample_png(), sample_png(), "a" * 64, "gemini", "test-image-model"
        )
        execute_carousel_visual_job.call_local(self.job.pk)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, CarouselVisualJob.Status.COMPLETED)
        assets = list(self.draft.carousel_assets.order_by("slide_number"))
        self.assertEqual(len(assets), 2)
        self.assertTrue(all(asset.image and asset.background_image and asset.status == CarouselSlideAsset.Status.READY for asset in assets))
        self.assertTrue(all(asset.width == 1080 and asset.height == 1350 for asset in assets))
        self.assertEqual(generate.call_count, 2)

    @patch("content.tasks.enqueue_carousel_visual_job")
    def test_stale_running_visual_job_is_requeued(self, enqueue):
        self.job.status = CarouselVisualJob.Status.RUNNING
        self.job.attempt_count = 1
        self.job.last_activity_at = timezone.now() - timedelta(hours=1)
        self.job.save(update_fields=["status", "attempt_count", "last_activity_at"])
        with self.captureOnCommitCallbacks(execute=True):
            recovered = recover_stale_carousel_visual_jobs.call_local()
        self.job.refresh_from_db()
        self.assertEqual(recovered, 1)
        self.assertEqual(self.job.status, CarouselVisualJob.Status.QUEUED)
        enqueue.assert_called_once_with(self.job.pk)

    @patch("content.tasks.generate_composed_slide")
    def test_worker_keeps_previous_image_when_regeneration_fails(self, generate):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft,
            slide_number=1,
            status=CarouselSlideAsset.Status.READY,
        )
        asset.image.save("existing.png", ContentFile(sample_png()), save=True)
        previous_name = asset.image.name
        generate.side_effect = RuntimeError("provider unavailable")
        job = CarouselVisualJob.objects.create(
            owner=self.user,
            draft=self.draft,
            provider_name="gemini",
            model_name="test-image-model",
            slide_numbers=[1],
        )
        execute_carousel_visual_job.call_local(job.pk)
        asset.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual(asset.image.name, previous_name)
        self.assertEqual(asset.status, CarouselSlideAsset.Status.FAILED)
        self.assertEqual(job.status, CarouselVisualJob.Status.FAILED)


    @patch("content.tasks.generate_composed_slide")
    def test_pollinations_cooldown_resumes_remaining_slides_without_duplicate_calls(self, generate):
        from ai_providers.image_services import ImageProviderCooldown
        from huey import RetryTask

        self.job.provider_name = "pollinations"
        self.job.model_name = "sana"
        self.job.save(update_fields=["provider_name", "model_name"])
        success = (sample_png(), sample_png(), "a" * 64, "pollinations", "sana")
        generate.side_effect = [success, ImageProviderCooldown(45), success]
        with self.assertRaises(RetryTask):
            execute_carousel_visual_job.call_local(self.job.pk)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, CarouselVisualJob.Status.QUEUED)
        self.assertEqual(self.job.attempt_count, 0)
        self.assertEqual(self.draft.carousel_assets.get(slide_number=1).status, CarouselSlideAsset.Status.READY)
        execute_carousel_visual_job.call_local(self.job.pk)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, CarouselVisualJob.Status.COMPLETED)
        self.assertEqual([call.kwargs["slide_number"] for call in generate.call_args_list], [1, 2, 2])

    @patch("content.tasks.generate_composed_slide")
    def test_provider_access_error_is_actionable_and_does_not_expose_raw_error(self, generate):
        import requests

        response = requests.Response()
        response.status_code = 403
        generate.side_effect = requests.HTTPError("secret-example-token", response=response)
        execute_carousel_visual_job.call_local(self.job.pk)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, CarouselVisualJob.Status.FAILED)
        self.assertIn("rejected access", self.job.error_message)
        for asset in self.draft.carousel_assets.all():
            self.assertIn("rejected access", asset.error_message)
            self.assertNotIn("secret-example-token", asset.error_message)
        self.assertNotIn("secret-example-token", self.job.error_message)


class CarouselVisualStudioTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="visual-studio-owner", password="pass12345")
        self.other = User.objects.create_user(username="visual-studio-other", password="pass12345")
        self.draft = sample_draft(self.owner)
        self.client.login(username="visual-studio-owner", password="pass12345")

    def test_visual_studio_renders_text_and_slide_navigation(self):
        response = self.client.get(reverse("content:visual_studio", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Carousel Visual Studio")
        self.assertContains(response, "Make AI useful in your daily work")
        self.assertContains(response, "data-visual-next")

    def test_owner_can_refresh_saved_typography_without_regenerating_images(self):
        asset = CarouselSlideAsset.objects.create(
            draft=self.draft, slide_number=1, art_direction="editorial",
        )
        asset.background_image.save("source.png", ContentFile(sample_png()), save=False)
        asset.image.save("old-composition.png", ContentFile(sample_png()), save=True)
        old_name = asset.image.name
        response = self.client.post(reverse("content:recompose_visuals", args=[self.draft.pk]))
        self.assertRedirects(response, reverse("content:visual_studio", args=[self.draft.pk]))
        asset.refresh_from_db()
        self.assertNotEqual(asset.image.name, old_name)
        self.assertEqual(asset.status, CarouselSlideAsset.Status.READY)
        self.assertFalse(asset.is_stale)
        self.assertTrue(asset.background_image)
        self.assertIn("slide-01-composed", asset.image.name)

    def test_owner_can_download_composed_slide_image(self):
        asset = CarouselSlideAsset.objects.create(draft=self.draft, slide_number=1)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        response = self.client.get(reverse("content:download_visual", args=[self.draft.pk, 1]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("attachment;", response["Content-Disposition"])
        self.assertGreater(len(response.content), 100)

    def test_other_user_cannot_view_visual_studio_or_download_image(self):
        asset = CarouselSlideAsset.objects.create(draft=self.draft, slide_number=1)
        asset.image.save("slide.png", ContentFile(sample_png()), save=True)
        self.client.logout()
        self.client.login(username="visual-studio-other", password="pass12345")
        self.assertEqual(self.client.get(reverse("content:visual_studio", args=[self.draft.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("content:download_visual", args=[self.draft.pk, 1])).status_code, 404)
