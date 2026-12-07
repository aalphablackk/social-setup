from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from brands.models import Brand
from research.models import ResearchFinding, ResearchSession
from .forms import ContentBriefForm
from .services.generation import ContentGenerationError, _build_context

User = get_user_model()


@override_settings(GEMINI_API_KEY="test-key", OPENAI_API_KEY="")
class ProfileResearchIsolationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="profile-owner", password="pass12345")
        self.brand_a = Brand.objects.create(name="Brand A", brand_type="business", created_by=self.user)
        self.brand_b = Brand.objects.create(name="Brand B", brand_type="creator", created_by=self.user)
        self.session_a = ResearchSession.objects.create(
            title="A research", research_brief="A brief", created_by=self.user,
            brand=self.brand_a, status=ResearchSession.Status.COMPLETED,
        )
        self.session_b = ResearchSession.objects.create(
            title="B research", research_brief="B brief", created_by=self.user,
            brand=self.brand_b, status=ResearchSession.Status.COMPLETED,
        )
        self.independent_session = ResearchSession.objects.create(
            title="Independent research", research_brief="Independent brief",
            created_by=self.user, status=ResearchSession.Status.COMPLETED,
        )
        self.finding_a = ResearchFinding.objects.create(
            session=self.session_a, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="A topic", finding="A evidence",
        )
        self.finding_b = ResearchFinding.objects.create(
            session=self.session_b, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="B topic", finding="B evidence",
        )
        self.independent_finding = ResearchFinding.objects.create(
            session=self.independent_session, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="Independent topic", finding="Independent evidence",
        )

    def test_bound_independent_form_only_offers_independent_research(self):
        form = ContentBriefForm(data={"brand": ""}, user=self.user)
        self.assertEqual(list(form.fields["research_finding"].queryset), [self.independent_finding])

    def test_selected_brand_form_only_offers_that_brands_research(self):
        form = ContentBriefForm(data={"brand": str(self.brand_a.pk)}, user=self.user)
        self.assertEqual(list(form.fields["research_finding"].queryset), [self.finding_a])

    def test_service_rejects_other_brand_research_for_selected_brand(self):
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.user, brand=self.brand_a, finding=self.finding_b)

    def test_service_rejects_brand_research_for_independent_content(self):
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.user, brand=None, finding=self.finding_a)

    def test_service_accepts_matching_brand_research(self):
        context = _build_context(user=self.user, brand=self.brand_a, finding=self.finding_a)
        self.assertEqual(context["brand"]["name"], "Brand A")
        self.assertEqual(context["research"]["finding_id"], self.finding_a.pk)

    def test_service_accepts_independent_research_for_independent_content(self):
        context = _build_context(user=self.user, brand=None, finding=self.independent_finding)
        self.assertIsNone(context["brand"])
        self.assertEqual(context["research"]["finding_id"], self.independent_finding.pk)

    def test_service_rejects_archived_brand(self):
        self.brand_a.is_active = False
        self.brand_a.save(update_fields=["is_active"])
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.user, brand=self.brand_a, finding=None)
