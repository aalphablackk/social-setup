from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from brands.models import Brand
from research.models import ResearchFinding, ResearchSession
from .models import ContentDraft, ContentDraftResearchSource

User = get_user_model()


class DraftResearchSourceIsolationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="source-owner", password="pass12345")
        self.brand_a = Brand.objects.create(name="Brand A", brand_type="business", created_by=self.user)
        self.brand_b = Brand.objects.create(name="Brand B", brand_type="creator", created_by=self.user)
        self.draft_a = ContentDraft.objects.create(
            owner=self.user, brand=self.brand_a, title="Draft A", topic="Topic A"
        )
        self.independent_draft = ContentDraft.objects.create(
            owner=self.user, title="Independent draft", topic="Independent topic"
        )
        self.session_a = ResearchSession.objects.create(
            title="Brand A research", research_brief="Brief", created_by=self.user,
            brand=self.brand_a, status=ResearchSession.Status.COMPLETED,
        )
        self.session_b = ResearchSession.objects.create(
            title="Brand B research", research_brief="Brief", created_by=self.user,
            brand=self.brand_b, status=ResearchSession.Status.COMPLETED,
        )
        self.independent_session = ResearchSession.objects.create(
            title="Independent research", research_brief="Brief", created_by=self.user,
            status=ResearchSession.Status.COMPLETED,
        )
        self.incomplete_session = ResearchSession.objects.create(
            title="Incomplete research", research_brief="Brief", created_by=self.user,
            brand=self.brand_a, status=ResearchSession.Status.DRAFT,
        )
        self.finding_a = self._finding(self.session_a, "A finding")
        self.finding_b = self._finding(self.session_b, "B finding")
        self.independent_finding = self._finding(self.independent_session, "Independent finding")
        self.incomplete_finding = self._finding(self.incomplete_session, "Incomplete finding")

    def _finding(self, session, finding):
        return ResearchFinding.objects.create(
            session=session,
            finding_type=ResearchFinding.FindingType.TOPIC,
            finding=finding,
        )

    def test_matching_brand_research_can_be_attached(self):
        source = ContentDraftResearchSource.objects.create(
            draft=self.draft_a, finding=self.finding_a
        )
        self.assertEqual(source.pk, ContentDraftResearchSource.objects.get(
            draft=self.draft_a, finding=self.finding_a
        ).pk)

    def test_independent_research_can_be_attached_to_independent_draft(self):
        ContentDraftResearchSource.objects.create(
            draft=self.independent_draft, finding=self.independent_finding
        )

    def test_rejects_another_brands_research(self):
        with self.assertRaises(ValidationError):
            ContentDraftResearchSource.objects.create(
                draft=self.draft_a, finding=self.finding_b
            )

    def test_rejects_brand_research_for_independent_draft(self):
        with self.assertRaises(ValidationError):
            ContentDraftResearchSource.objects.create(
                draft=self.independent_draft, finding=self.finding_a
            )

    def test_rejects_independent_research_for_branded_draft(self):
        with self.assertRaises(ValidationError):
            ContentDraftResearchSource.objects.create(
                draft=self.draft_a, finding=self.independent_finding
            )

    def test_rejects_incomplete_research_session(self):
        with self.assertRaises(ValidationError):
            ContentDraftResearchSource.objects.create(
                draft=self.draft_a, finding=self.incomplete_finding
            )
