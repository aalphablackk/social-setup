from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from research.models import (
    ResearchFinding,
    ResearchItem,
    ResearchRun,
    ResearchSession,
    ResearchSource,
)
from research.services.intelligence import ResearchIntelligenceService


User = get_user_model()


class ResearchIntelligenceFreshnessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="research_intelligence_user",
            password="test-password",
        )
        self.session = ResearchSession.objects.create(
            created_by=self.user,
            title="Freshness research",
            research_brief="Check whether findings use source dates.",
        )
        self.run = ResearchRun.objects.create(
            session=self.session,
            status=ResearchRun.Status.COMPLETED,
        )
        self.source = ResearchSource.objects.create(
            session=self.session,
            source_type=ResearchSource.SourceType.WEB,
            name="Research source",
        )

    def create_finding(self, published_at):
        item = ResearchItem.objects.create(
            source=self.source,
            title="Supporting source",
            url=f"https://example.com/{ResearchItem.objects.count()}",
            raw_content="Evidence for the finding.",
            published_at=published_at,
        )
        finding = ResearchFinding.objects.create(
            session=self.session,
            run=self.run,
            research_item=item,
            finding_type=ResearchFinding.FindingType.TREND,
            topic=f"Trend {item.pk}",
            finding="The source describes this trend.",
            confidence=ResearchFinding.Confidence.MEDIUM,
            importance=6,
        )
        finding.supporting_items.add(item)
        return finding

    def test_old_source_does_not_look_recent_just_because_it_was_collected_now(self):
        self.create_finding(
            timezone.now() - timedelta(days=365)
        )

        result = ResearchIntelligenceService().get_what_matters_now(
            self.session
        )

        self.assertEqual(result[0]["recency_score"], 25.0)

    def test_unknown_publication_date_does_not_get_a_freshness_boost(self):
        self.create_finding(None)

        result = ResearchIntelligenceService().get_what_matters_now(
            self.session
        )

        self.assertEqual(result[0]["recency_score"], 25.0)

    def test_recently_published_source_receives_a_high_freshness_score(self):
        self.create_finding(
            timezone.now() - timedelta(hours=6)
        )

        result = ResearchIntelligenceService().get_what_matters_now(
            self.session
        )

        self.assertEqual(result[0]["recency_score"], 100.0)
