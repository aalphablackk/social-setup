from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from brands.models import Brand, BrandKnowledge
from research.models import ResearchSession
from content.models import ContentDraft, ContentGenerationJob, CarouselSlideAsset, CarouselVisualJob


User = get_user_model()


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DashboardAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="dashboard_user",
            password="test-password-123",
            first_name="Taylor",
        )
        self.client.force_login(self.user)

    def create_brand(self, **kwargs):
        defaults = {
            "name": "Taylor Studio",
            "brand_type": Brand.BrandType.BUSINESS,
            "industry": "technology",
            "created_by": self.user,
        }
        defaults.update(kwargs)
        return Brand.objects.create(**defaults)

    def test_dashboard_requires_authentication(self):
        self.client.logout()
        response = self.client.get(reverse("home"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('home')}",
        )

    def test_authenticated_user_sees_personalized_greeting(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Taylor")
        self.assertNotContains(response, "Good afternoon, James")

    def test_workspace_uses_shared_brand_mark_and_favicon(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "wb-brand-lockup")
        self.assertContains(response, "favicon.svg")

    def test_stepper_starts_with_brand_setup_for_new_user(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["completed_steps"], 0)
        self.assertEqual(response.context["progress_percent"], 0)
        self.assertEqual(
            response.context["onboarding_steps"][0]["url"],
            reverse("brands:create"),
        )
        self.assertContains(response, "Get started with Workbeam")
        self.assertContains(response, "Set up brand")

    def test_existing_brand_completes_profile_step_only(self):
        brand = self.create_brand()

        response = self.client.get(reverse("home"))

        self.assertTrue(response.context["onboarding_steps"][0]["complete"])
        self.assertFalse(response.context["onboarding_steps"][1]["complete"])
        self.assertEqual(
            response.context["onboarding_steps"][0]["url"],
            reverse("brands:update", args=[brand.pk]),
        )
        self.assertEqual(
            response.context["onboarding_steps"][1]["url"],
            reverse("brands:knowledge", args=[brand.pk]),
        )

    def test_active_brand_knowledge_completes_brand_brain_step(self):
        brand = self.create_brand()
        BrandKnowledge.objects.create(
            brand=brand,
            knowledge_type=BrandKnowledge.KnowledgeType.VOICE,
            content="Clear, useful and approachable.",
        )

        response = self.client.get(reverse("home"))

        self.assertTrue(response.context["onboarding_steps"][1]["complete"])
        self.assertEqual(response.context["completed_steps"], 2)

    def test_inactive_knowledge_does_not_complete_brand_brain_step(self):
        brand = self.create_brand()
        BrandKnowledge.objects.create(
            brand=brand,
            knowledge_type=BrandKnowledge.KnowledgeType.VOICE,
            content="Archived voice notes.",
            is_active=False,
        )

        response = self.client.get(reverse("home"))

        self.assertFalse(response.context["onboarding_steps"][1]["complete"])

    def test_completed_brand_research_completes_research_step(self):
        brand = self.create_brand()
        ResearchSession.objects.create(
            brand=brand,
            title="Audience research",
            research_brief="Understand the target audience.",
            status=ResearchSession.Status.COMPLETED,
            created_by=self.user,
        )

        response = self.client.get(reverse("home"))

        self.assertTrue(response.context["onboarding_steps"][2]["complete"])
        self.assertEqual(response.context["completed_steps"], 2)

    def test_another_users_research_does_not_complete_current_users_step(self):
        brand = self.create_brand()
        other_user = User.objects.create_user(
            username="other_dashboard_user",
            password="test-password-123",
        )
        ResearchSession.objects.create(
            brand=brand,
            title="Someone else's research",
            research_brief="A separate user's work.",
            status=ResearchSession.Status.COMPLETED,
            created_by=other_user,
        )

        response = self.client.get(reverse("home"))

        self.assertFalse(response.context["onboarding_steps"][2]["complete"])

    def test_dashboard_does_not_show_sample_content_or_dead_actions(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Manage your brands")
        self.assertContains(response, "Explore research")
        self.assertContains(response, "Open Content Studio")
        self.assertNotContains(response, "AI TEAM INSIGHT")
        self.assertNotContains(response, "12 found")
        self.assertNotContains(response, 'href="#"')
        self.assertNotIn("opportunities_count", response.context)
        self.assertNotIn("drafts_count", response.context)

    def test_content_creation_is_available_from_onboarding_and_workspace(self):
        response = self.client.get(reverse("home"))
        content_step = response.context["content_step"]

        self.assertTrue(content_step["available"])
        self.assertFalse(content_step["complete"])
        self.assertEqual(content_step["url"], reverse("content:create"))
        self.assertEqual(content_step["cta"], "Create content")
        self.assertContains(response, "Available now")
        self.assertContains(response, reverse("content:create"))
        self.assertContains(response, "Open Content Studio")
        self.assertNotContains(response, "Not available yet")
        # Other roadmap items in the shared sidebar legitimately remain "Coming soon".

    def test_workspace_scope_and_direct_new_work_links(self):
        first = self.create_brand(name="First brand")
        second = self.create_brand(name="Second brand")
        response = self.client.get(reverse("home"), {"brand": str(first.pk)})
        self.assertEqual(response.context["active_brand"], first)
        self.assertEqual(response.context["new_content_url"], reverse("content:create") + f"?brand={first.pk}")
        self.assertEqual(response.context["new_research_url"], reverse("research:create") + f"?brand={first.pk}")
        self.assertContains(response, second.name)
        content = self.client.get(response.context["new_content_url"])
        self.assertEqual(content.context["form"].initial["brand"], str(first.pk))
        research = self.client.get(response.context["new_research_url"])
        self.assertEqual(research.context["form_data"]["brand"], str(first.pk))
        self.assertEqual(research.context["form_data"]["mode"], "connected")
        self.assertFalse(ResearchSession.objects.exists())
        self.assertFalse(ContentGenerationJob.objects.exists())

    def test_dashboard_never_selects_another_users_brand(self):
        other = User.objects.create_user(username="other-owner")
        private = self.create_brand(name="Other owner's brand", created_by=other)
        own = self.create_brand(name="Owned brand")
        response = self.client.get(reverse("home"), {"brand": str(private.pk)})
        self.assertEqual(response.context["active_brand"], own)
        self.assertNotContains(response, private.name)
        content = self.client.get(reverse("content:create"), {"brand": str(private.pk)})
        self.assertNotIn("brand", content.context["form"].initial)
        research = self.client.get(reverse("research:create"), {"brand": str(private.pk)})
        self.assertEqual(research.context["form_data"], {})

    def create_draft(self, brand=None, **kwargs):
        fields = {
            "owner": self.user, "brand": brand, "title": "Saved draft",
            "topic": "Workflow", "package": {"carousel": [{"heading": "A"}, {"heading": "B"}]},
        }
        fields.update(kwargs)
        return ContentDraft.objects.create(**fields)

    def test_saved_carousel_has_honest_visual_progress_and_export_links(self):
        brand = self.create_brand()
        draft = self.create_draft(brand=brand)
        CarouselSlideAsset.objects.create(draft=draft, slide_number=1, image="one.png")
        stale = CarouselSlideAsset.objects.create(
            draft=draft, slide_number=2, image="two.png", is_stale=True,
        )
        response = self.client.get(reverse("home"))
        self.assertTrue(response.context["content_step"]["complete"])
        self.assertEqual(response.context["content_step"]["url"], reverse("content:detail", args=[draft.pk]))
        self.assertEqual(response.context["visual_summary"]["recorded_ready"], 1)
        self.assertFalse(response.context["visual_summary"]["current_visuals"])
        self.assertContains(response, "1 of 2 slides have current saved image records")
        self.assertContains(response, reverse("content:visual_studio", args=[draft.pk]))
        self.assertContains(response, reverse("content:download_document", args=[draft.pk]))
        stale.is_stale = False
        stale.save(update_fields=["is_stale"])
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Visual records ready")
        self.assertTrue(response.context["visual_summary"]["current_visuals"])

    def test_queued_content_and_visual_jobs_are_resumable_not_restarted(self):
        brand = self.create_brand()
        draft = self.create_draft(brand=brand)
        job = ContentGenerationJob.objects.create(
            owner=self.user, payload={"brand_id": brand.pk}, status="running",
        )
        CarouselVisualJob.objects.create(
            owner=self.user, draft=draft, provider_name="gemini",
            model_name="test-model", slide_numbers=[1], status="queued",
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["content_step"]["url"], reverse("content:generation_status", args=[job.pk]))
        self.assertTrue(response.context["visual_summary"]["job_running"])
        self.assertContains(response, "Resume generation")
        self.assertRegex(
            response.content.decode(),
            r'<article class="wb-onboarding-step is-current">\s*'
            r'<div class="wb-onboarding-marker" aria-hidden="true">\s*4\s*</div>',
        )
        self.assertEqual(ContentGenerationJob.objects.count(), 1)
        self.assertEqual(CarouselVisualJob.objects.count(), 1)

    def test_independent_script_draft_and_archived_or_unowned_drafts(self):
        brand = self.create_brand()
        other = User.objects.create_user(username="external")
        script = self.create_draft(
            title="Independent script", package={"script": {"hook": "A"}},
            content_format=ContentDraft.Format.TALKING_HEAD,
        )
        self.create_draft(brand=brand, title="Brand draft")
        self.create_draft(title="Archived hidden", status=ContentDraft.Status.ARCHIVED)
        self.create_draft(owner=other, title="Not mine")
        job = ContentGenerationJob.objects.create(
            owner=self.user, payload={"brand_id": None}, status="failed",
        )
        response = self.client.get(reverse("home"), {"brand": "independent"})
        self.assertEqual(response.context["latest_draft"], script)
        self.assertEqual(response.context["resumable_job"], job)
        self.assertEqual(response.context["visual_summary"]["slide_count"], 0)
        self.assertContains(response, "This draft has no carousel")
        self.assertNotContains(response, "Brand draft")
        self.assertNotContains(response, "Archived hidden")
        self.assertNotContains(response, "Not mine")



@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class LandingPageTests(TestCase):
    def test_public_landing_page_is_available_to_anonymous_visitors(self):
        response = self.client.get(reverse("landing"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "landing.html")
        self.assertEqual(response.context["primary_url"], reverse("accounts:register"))
        self.assertEqual(response.context["brand_url"], reverse("accounts:register"))
        self.assertEqual(response.context["research_url"], reverse("accounts:register"))
        self.assertContains(response, "Create better content by understanding")
        self.assertContains(response, "THE WORKFLOW")
        self.assertContains(response, "wb-brand-lockup")
        self.assertContains(response, "favicon.svg")

    def test_landing_page_remains_public_for_authenticated_users(self):
        user = User.objects.create_user(
            username="landing_member",
            password="test-password-123",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("landing"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["primary_url"], reverse("home"))
        self.assertEqual(response.context["brand_url"], reverse("brands:list"))
        self.assertEqual(response.context["research_url"], reverse("research:home"))
        self.assertContains(response, "Go to your workspace")

    def test_product_tour_explains_current_and_planned_workflows(self):
        response = self.client.get(reverse("landing"))

        self.assertContains(response, "Brand Brain")
        self.assertContains(response, "Research")
        self.assertContains(response, "In development")
        self.assertContains(response, 'role="tablist"')
