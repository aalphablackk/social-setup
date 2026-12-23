
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from brands.models import Brand
from research.services.analyzer import ResearchAnalyzer
from research.models import (
    ResearchItem,
    ResearchRun,
    ResearchRunItem,
    ResearchSession,
    ResearchSource,
    ResearchFinding
)
from research.services.run import ResearchRunService
from research.services.web import WebResearchService

# Create your tests here.

User = get_user_model()


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ResearchViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="research_view_user",
            password="test-password",
        )
        self.other_user = User.objects.create_user(
            username="research_view_other",
            password="test-password",
        )
        self.brand = Brand.objects.create(
            name="Research Brand",
            brand_type=Brand.BrandType.BUSINESS,
            created_by=self.user,
        )
        self.other_brand = Brand.objects.create(
            name="Other User Brand",
            brand_type=Brand.BrandType.BUSINESS,
            created_by=self.other_user,
        )
        self.client.force_login(self.user)

    def test_create_rejects_unknown_research_mode(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": "unsupported",
                "title": "Test research",
                "research_brief": "Understand the market.",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            ResearchSession.objects.filter(created_by=self.user).exists()
        )

    def test_connected_research_requires_a_brand(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": ResearchSession.Mode.CONNECTED,
                "title": "Test research",
                "research_brief": "Understand the market.",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Choose a brand", status_code=400)
        self.assertFalse(
            ResearchSession.objects.filter(created_by=self.user).exists()
        )

    def test_connected_research_rejects_malformed_brand_id(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": ResearchSession.Mode.CONNECTED,
                "brand": "not-a-number",
                "title": "Test research",
                "research_brief": "Understand the market.",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Choose a valid brand", status_code=400)
        self.assertFalse(ResearchSession.objects.exists())

    def test_connected_research_cannot_use_another_users_brand(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": ResearchSession.Mode.CONNECTED,
                "brand": self.other_brand.pk,
                "title": "Test research",
                "research_brief": "Understand the market.",
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(ResearchSession.objects.exists())

    def test_valid_independent_research_is_created_and_opens_detail(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": ResearchSession.Mode.INDEPENDENT,
                "title": "Independent research",
                "research_brief": "Understand the market.",
                "depth": ResearchSession.Depth.QUICK,
            },
        )

        session = ResearchSession.objects.get(created_by=self.user)
        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertIsNone(session.brand)
        self.assertEqual(session.mode, ResearchSession.Mode.INDEPENDENT)
        self.assertEqual(session.depth, ResearchSession.Depth.QUICK)

    def test_valid_connected_research_uses_the_current_users_brand(self):
        response = self.client.post(
            reverse("research:create"),
            {
                "mode": ResearchSession.Mode.CONNECTED,
                "brand": self.brand.pk,
                "title": "Brand research",
                "research_brief": "Understand the audience.",
            },
        )

        session = ResearchSession.objects.get(created_by=self.user)
        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertEqual(session.brand, self.brand)

    def test_research_detail_is_private_to_its_owner(self):
        session = ResearchSession.objects.create(
            created_by=self.other_user,
            title="Private research",
            research_brief="Private brief.",
        )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_research_detail_displays_reliability_from_confidence_choice(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Reliability display test",
            research_brief="Check the finding labels.",
        )
        run = ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.COMPLETED,
            stage=ResearchRun.Stage.COMPLETED,
            stage_message="Research complete.",
        )
        ResearchFinding.objects.create(
            session=session,
            run=run,
            finding_type=ResearchFinding.FindingType.PROBLEM,
            topic="Audience problem",
            finding="A clear research finding.",
            confidence=ResearchFinding.Confidence.HIGH,
            importance=8,
        )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "High")
        self.assertContains(response, "reliability")
        self.assertContains(response, "100%")

    def test_research_signal_counts_include_all_finding_categories(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Finding category totals",
            research_brief="Check that every finding is counted.",
        )
        run = ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.COMPLETED,
            stage=ResearchRun.Stage.COMPLETED,
        )

        for finding_type in (
            ResearchFinding.FindingType.PROBLEM,
            ResearchFinding.FindingType.AUDIENCE_INSIGHT,
            ResearchFinding.FindingType.COMPETITOR_ACTIVITY,
        ):
            ResearchFinding.objects.create(
                session=session,
                run=run,
                finding_type=finding_type,
                topic="Category count test",
                finding="A supported test finding.",
                confidence=ResearchFinding.Confidence.HIGH,
                importance=7,
            )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        counts = {
            signal["label"]: signal["count"]
            for signal in response.context["signal_counts"]
        }
        self.assertEqual(sum(counts.values()), 3)
        self.assertEqual(counts["Problem"], 1)
        self.assertEqual(counts["Audience Insight"], 1)
        self.assertEqual(counts["Competitor Activity"], 1)
        self.assertContains(response, "Audience Insight")
        self.assertContains(response, "Competitor Activity")
        self.assertContains(response, "researchFindingsBreakdown")
        self.assertContains(response, "View breakdown")
        self.assertContains(response, "total findings")
        self.assertEqual(response.context["findings"].count(), 3)

    def test_research_run_rejects_get_requests(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Run method test",
            research_brief="Test the run endpoint.",
        )

        response = self.client.get(
            reverse("research:run", args=[session.pk])
        )

        self.assertEqual(response.status_code, 405)

    def test_status_is_pending_until_a_rerun_creates_its_new_run(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Research rerun",
            research_brief="Check the status while a rerun starts.",
            status=ResearchSession.Status.RESEARCHING,
        )
        ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.COMPLETED,
            stage=ResearchRun.Stage.COMPLETED,
            stage_message="Previous run complete.",
        )

        response = self.client.get(
            reverse("research:run_status", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "pending")
        self.assertEqual(
            response.json()["message"],
            "Your research is starting.",
        )

    @patch("research.views.enqueue_research_run")
    @patch("research.views.get_enabled_providers", return_value=["gemini"])
    @patch("research.views.get_provider_settings")
    def test_repeated_run_requests_start_only_one_worker(
        self,
        provider_settings_mock,
        enabled_providers_mock,
        queue_mock,
    ):
        provider_settings_mock.return_value.default_provider = "gemini"
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Duplicate run test",
            research_brief="Check that duplicate requests are blocked.",
        )
        url = reverse("research:run", args=[session.pk])

        queue_mock.return_value.id = "research-task-1"
        with self.captureOnCommitCallbacks(execute=True):
            first_response = self.client.post(url, {"provider": "gemini"})
            second_response = self.client.post(url, {"provider": "gemini"})

        session.refresh_from_db()
        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(queue_mock.call_count, 1)
        self.assertEqual(
            session.status,
            ResearchSession.Status.RESEARCHING,
        )

    @patch("research.views.enqueue_research_run")
    @patch("research.views.get_enabled_providers", return_value=["gemini"])
    @patch("research.views.get_provider_settings")
    def test_unavailable_provider_does_not_start_a_run(
        self,
        provider_settings_mock,
        enabled_providers_mock,
        queue_mock,
    ):
        provider_settings_mock.return_value.default_provider = "gemini"
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Provider validation test",
            research_brief="Check provider validation.",
        )

        response = self.client.post(
            reverse("research:run", args=[session.pk]),
            {"provider": "unknown"},
        )

        session.refresh_from_db()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(session.status, ResearchSession.Status.DRAFT)
        queue_mock.assert_not_called()

    def test_source_removal_rejects_get_requests(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Source method test",
            research_brief="Test the source endpoint.",
        )
        source = ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="Example",
        )

        response = self.client.get(
            reverse(
                "research:source_remove",
                args=[session.pk, source.pk],
            )
        )

        source.refresh_from_db()
        self.assertEqual(response.status_code, 405)
        self.assertTrue(source.is_active)

    def test_source_removal_soft_deletes_the_source(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Remove source test",
            research_brief="Test removing a source.",
        )
        source = ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="Example",
            url="https://example.com",
        )

        response = self.client.post(
            reverse(
                "research:source_remove",
                args=[session.pk, source.pk],
            )
        )

        source.refresh_from_db()
        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertFalse(source.is_active)
        self.assertTrue(ResearchSource.objects.filter(pk=source.pk).exists())

    def test_source_cannot_be_removed_from_another_users_session(self):
        session = ResearchSession.objects.create(
            created_by=self.other_user,
            title="Private source test",
            research_brief="Private session.",
        )
        source = ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="Private source",
        )

        response = self.client.post(
            reverse(
                "research:source_remove",
                args=[session.pk, source.pk],
            )
        )

        source.refresh_from_db()
        self.assertEqual(response.status_code, 404)
        self.assertTrue(source.is_active)

    def test_duplicate_source_domains_are_rejected(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Duplicate source test",
            research_brief="Test duplicate website sources.",
        )
        ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="Existing source",
            url="https://example.com/first",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "Duplicate source",
                "url": "https://www.example.com/another-page",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(session.sources.count(), 1)

    def test_only_one_general_web_source_can_be_added(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="General source test",
            research_brief="Search the wider web.",
        )
        ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="General web search",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "Another general source",
                "url": "",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(session.sources.count(), 1)

    def test_unsupported_source_type_is_not_saved(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Source type test",
            research_brief="Test supported source types.",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.INSTAGRAM,
                "name": "Instagram",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(session.sources.exists())

    def test_invalid_source_url_is_not_saved(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Source URL test",
            research_brief="Test source URL validation.",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "Broken source",
                "url": "not-a-valid-url",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(session.sources.exists())

    def test_valid_web_source_is_saved(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Source creation test",
            research_brief="Test adding a web source.",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "Example website",
                "url": "https://example.com/research",
            },
        )

        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertTrue(
            session.sources.filter(
                source_type=ResearchSource.SourceType.WEB,
                url="https://example.com/research",
                is_active=True,
            ).exists()
        )


    def test_research_detail_shows_previous_runs(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Research history test",
            research_brief="Review previous runs.",
        )
        ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.COMPLETED,
            stage=ResearchRun.Stage.COMPLETED,
            search_count=3,
            result_count=8,
        )
        ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.FAILED,
            stage=ResearchRun.Stage.FAILED,
            error_message="A temporary provider issue stopped this run.",
        )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Research history")
        self.assertContains(response, "Run #")
        self.assertContains(response, "8 sources collected")
        self.assertContains(
            response,
            "A temporary provider issue stopped this run.",
        )


    def test_failed_research_shows_error_and_retry_action(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Failed research",
            research_brief="Check retry guidance.",
            status=ResearchSession.Status.FAILED,
        )
        ResearchRun.objects.create(
            session=session,
            status=ResearchRun.Status.FAILED,
            stage=ResearchRun.Stage.FAILED,
            stage_message="Research failed.",
            error_message="The selected AI service is temporarily unavailable.",
        )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Try Research Again")
        self.assertContains(
            response,
            "The selected AI service is temporarily unavailable.",
        )


    def test_adding_general_source_replaces_website_filters(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Return to broad research",
            research_brief="Search the wider web.",
        )
        website_source = ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="Example website",
            url="https://example.com",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "General web research",
                "url": "",
            },
        )

        website_source.refresh_from_db()
        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertFalse(website_source.is_active)
        self.assertTrue(
            session.sources.filter(
                name="General web research",
                url="",
                is_active=True,
            ).exists()
        )


    def test_research_can_start_without_added_sources(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="General web research",
            research_brief="Understand the market.",
        )

        response = self.client.get(
            reverse("research:detail", args=[session.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Run Research")
        self.assertContains(
            response,
            "Workbeam will search the wider web automatically.",
        )


    def test_adding_a_website_replaces_general_web_source(self):
        session = ResearchSession.objects.create(
            created_by=self.user,
            title="Focus research",
            research_brief="Research this website.",
        )
        general_source = ResearchSource.objects.create(
            session=session,
            source_type=ResearchSource.SourceType.WEB,
            name="General web research",
        )

        response = self.client.post(
            reverse("research:source_add", args=[session.pk]),
            {
                "source_type": ResearchSource.SourceType.WEB,
                "name": "Example website",
                "url": "https://example.com",
            },
        )

        general_source.refresh_from_db()
        self.assertRedirects(
            response,
            reverse("research:detail", args=[session.pk]),
        )
        self.assertFalse(general_source.is_active)
        self.assertTrue(
            session.sources.filter(
                url="https://example.com",
                is_active=True,
            ).exists()
        )


@override_settings(
    TAVILY_API_KEY="test-key",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class WebResearchServiceTests(TestCase):
    """Test collection limits without making external API calls."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="research_tester",
            password="test-password",
        )

        self.session = ResearchSession.objects.create(
            created_by=self.user,
            title="Test research",
            research_brief="Understand audience needs.",
            depth=ResearchSession.Depth.STANDARD,
        )

        self.source = ResearchSource.objects.create(
            session=self.session,
            source_type="web",
            name="Web research",
        )

        self.run = ResearchRun.objects.create(
            session=self.session,
            depth=self.session.depth,
            status=ResearchRun.Status.RUNNING,
        )

    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.ResearchPlanner")
    def test_depth_limits(self, planner_class, tavily_class):
        cases = [
            ("quick", 2, 3),
            ("standard", 5, 5),
            ("deep", 8, 5),
        ]

        service = WebResearchService()
        service.search = lambda query, max_results=5, **kwargs: [
            {
                "title": f"Result {query}-{i}",
                "url": f"https://example.com/{query}/{i}",
                "raw_content": "Test research content",
                "published_at": None,
                "metadata": {},
            }
            for i in range(max_results)
        ]

        for depth, max_queries, results_per_query in cases:
            with self.subTest(depth=depth):
                self.session.depth = depth
                self.session.save(update_fields=["depth"])

                planner = planner_class.return_value
                planner.plan.return_value = [
                    f"query-{i}" for i in range(10)
                ]

                run = ResearchRun.objects.create(
                    session=self.session,
                    depth=depth,
                    status=ResearchRun.Status.RUNNING,
                )

                items = service.collect_for_session(
                    session=self.session,
                    run=run,
                )

                self.assertEqual(run.search_count, max_queries)
                self.assertEqual(
                    len(items),
                    max_queries * results_per_query,
                )
                self.assertEqual(
                    run.result_count,
                    max_queries * results_per_query,
                )

                run.delete()

    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.ResearchPlanner")
    def test_duplicate_urls_are_not_collected_twice(
        self, planner_class, tavily_class
    ):
        planner_class.return_value.plan.return_value = [
            "first query",
            "second query",
        ]

        service = WebResearchService()
        service.search = lambda query, max_results=5, **kwargs: [
            {
                "title": "Same result",
                "url": "https://example.com/shared",
                "raw_content": "Shared content",
                "published_at": None,
                "metadata": {},
            }
        ]

        items = service.collect_for_session(
            session=self.session,
            run=self.run,
        )

        self.assertEqual(len(items), 1)
        self.assertEqual(
            ResearchRunItem.objects.filter(run=self.run).count(),
            1,
        )

    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.ResearchPlanner")
    def test_missing_web_source_creates_general_web_source(
        self, planner_class, tavily_class
    ):
        self.source.delete()
        planner_class.return_value.plan.return_value = ["audience research"]

        service = WebResearchService()
        service.search = lambda query, max_results=5, **kwargs: [
            {
                "title": "General web result",
                "url": "https://news.example.com/article",
                "raw_content": "Useful research evidence.",
                "published_at": None,
                "metadata": {},
            }
        ]

        items = service.collect_for_session(
            session=self.session,
            run=self.run,
        )

        general_source = ResearchSource.objects.get(
            session=self.session,
            is_active=True,
        )
        self.assertEqual(general_source.name, "General web research")
        self.assertEqual(general_source.url, "")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, general_source)
        planner_class.assert_called_once_with(
            provider_name=self.run.provider,
            research_run=self.run,
        )

    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.ResearchPlanner")
    def test_publication_dates_are_parsed_and_unknown_dates_are_kept(
        self, planner_class, tavily_class
    ):
        planner_class.return_value.plan.return_value = ["audience research"]
        service = WebResearchService()
        service.search = lambda query, max_results=5, **kwargs: [
            {
                "title": "Dated source",
                "url": "https://example.com/dated",
                "raw_content": "Published source content.",
                "published_at": "2025-03-02",
                "metadata": {},
            },
            {
                "title": "Undated source",
                "url": "https://example.com/undated",
                "raw_content": "Source with an unclear date.",
                "published_at": "last week",
                "metadata": {},
            },
        ]

        items = service.collect_for_session(
            session=self.session,
            run=self.run,
        )
        items_by_url = {item.url: item for item in items}

        self.assertEqual(
            items_by_url["https://example.com/dated"].published_at.date().isoformat(),
            "2025-03-02",
        )
        undated = items_by_url["https://example.com/undated"]
        self.assertIsNone(undated.published_at)
        self.assertEqual(
            undated.metadata["published_date_raw"],
            "last week",
        )

    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.ResearchPlanner")
    def test_selected_website_filters_search_and_owns_its_results(
        self,
        planner_class,
        tavily_class,
    ):
        self.source.url = "https://example.com/research"
        self.source.save(update_fields=["url"])
        planner_class.return_value.plan.return_value = [
            "market research query",
        ]
        tavily_class.return_value.search.return_value = {
            "results": [
                {
                    "title": "Example research result",
                    "url": "https://www.example.com/article",
                    "raw_content": "Useful source content.",
                    "published_date": None,
                    "score": 0.9,
                }
            ]
        }

        service = WebResearchService()
        items = service.collect_for_session(
            session=self.session,
            run=self.run,
        )

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, self.source)
        search_kwargs = tavily_class.return_value.search.call_args.kwargs
        self.assertEqual(search_kwargs["include_domains"], ["example.com"])
        self.assertEqual(search_kwargs["include_domains_mode"], "restrict")



    @patch("research.services.web.AgentReachService")
    @patch("research.services.web.ResearchPlanner")
    def test_agent_reach_is_primary_collector_and_persists_provenance(
        self, planner_class, agent_reach_class
    ):
        planner_class.return_value.plan.return_value = ["audience research"]
        agent_reach_class.return_value.channel_status = {}
        agent_reach_class.return_value.search.return_value = [{
            "title": "Agent Reach evidence",
            "url": "https://example.com/agent-reach",
            "raw_content": "Evidence collected by Agent Reach.",
            "published_at": "2026-12-18T10:00:00Z",
            "metadata": {
                "collector": "agent_reach",
                "source_platform": "web",
                "provenance": "agent-reach:web",
            },
        }]
        service = WebResearchService()
        with patch.object(
            service,
            "search",
            side_effect=AssertionError("Tavily must not run when Agent Reach returns evidence."),
        ):
            items = service.collect_for_session(session=self.session, run=self.run)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].metadata["collector"], "agent_reach")
        self.assertEqual(items[0].metadata["provenance"], "agent-reach:web")
        self.run.refresh_from_db()
        self.assertEqual(self.run.collection_status["primary_source"], "agent_reach")
        self.assertEqual(self.run.collection_status["agent_reach"], "available")
        self.assertEqual(self.run.tavily_request_count, 0)

    @override_settings(TAVILY_API_KEY="")
    @patch("research.services.web.TavilyClient")
    @patch("research.services.web.AgentReachService")
    def test_missing_tavily_credentials_do_not_count_a_request(self, agent, client):
        self.run.queries = ["fallback"]
        agent.return_value.search.return_value = []
        with self.assertRaisesMessage(ValueError, "TAVILY_API_KEY"):
            WebResearchService().collect_for_session(self.session, self.run)
        self.run.refresh_from_db()
        client.assert_not_called()
        self.assertEqual(self.run.tavily_request_count, 0)
        self.assertFalse(self.run.completed_queries)

    @patch("research.services.web.AgentReachService")
    def test_tavily_timeout_counts_one_attempt_and_keeps_query_pending(self, agent):
        self.run.queries = ["fallback"]
        agent.return_value.search.return_value = []
        service = WebResearchService()
        service.client = Mock()
        service.client.search.side_effect = TimeoutError("timeout")
        with self.assertRaises(TimeoutError):
            service.collect_for_session(self.session, self.run)
        self.run.refresh_from_db()
        service.client.search.assert_called_once()
        self.assertEqual(self.run.tavily_request_count, 1)
        self.assertFalse(self.run.completed_queries)

    @patch("research.services.web.AgentReachService")
    @patch("research.services.web.ResearchPlanner")
    def test_tavily_is_used_when_agent_reach_returns_no_usable_evidence(
        self, planner_class, agent_reach_class
    ):
        planner_class.return_value.plan.return_value = ["audience research"]
        agent_reach_class.return_value.channel_status = {}
        agent_reach_class.return_value.search.return_value = []
        service = WebResearchService()
        service.client = Mock()
        service.client.search.return_value = {"results": [{
            "title": "Tavily fallback evidence",
            "url": "https://example.com/tavily-fallback",
            "raw_content": "Fallback evidence.",
            "published_at": None,
            "score": 0.9,
        }]}

        items = service.collect_for_session(session=self.session, run=self.run)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].metadata["collector"], "tavily")
        self.run.refresh_from_db()
        self.assertEqual(self.run.collection_status["agent_reach"], "no_results")
        self.assertEqual(self.run.collection_status["tavily"], "used_as_fallback")
        self.assertEqual(self.run.tavily_request_count, 1)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ResearchRunServiceTests(TestCase):
    """Test run orchestration with collection and analysis mocked."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="run_tester",
            password="test-password",
        )

        self.session = ResearchSession.objects.create(
            created_by=self.user,
            title="Run service test",
            research_brief="Test research execution.",
            depth=ResearchSession.Depth.QUICK,
        )

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_successful_run_records_depth_and_completes(
        self, web_service_class, analyzer_class
    ):
        web_service_class.return_value.collect_for_session.return_value = []

        analyzer_class.return_value.analyze.return_value = {
            "summary": "Research completed successfully.",
            "findings": [],
        }

        run = ResearchRunService().execute(self.session)

        self.session.refresh_from_db()
        run.refresh_from_db()

        self.assertEqual(run.depth, ResearchSession.Depth.QUICK)
        self.assertEqual(run.status, ResearchRun.Status.COMPLETED)
        self.assertEqual(self.session.status, ResearchSession.Status.COMPLETED)
        self.assertEqual(
            self.session.summary,
            "Research completed successfully.",
        )
        self.assertIsNotNone(run.completed_at)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_collection_failure_marks_run_failed(
        self, web_service_class, analyzer_class
    ):
        web_service_class.return_value.collect_for_session.side_effect = (
            ValueError("Simulated collection failure")
        )

        with self.assertRaisesMessage(
            ValueError,
            "Simulated collection failure",
        ):
            ResearchRunService().execute(self.session)

        self.session.refresh_from_db()

        run = ResearchRun.objects.get(session=self.session)

        self.assertEqual(run.status, ResearchRun.Status.FAILED)
        self.assertEqual(
            run.error_message,
            "Research could not be completed due to an unexpected error. "
            "Please try again.",
        )
        self.assertEqual(self.session.status, ResearchSession.Status.FAILED)
        self.assertIsNotNone(run.completed_at)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_successful_run_saves_findings(
        self, web_service_class, analyzer_class
    ):
        source = ResearchSource.objects.create(
            session=self.session,
            source_type=ResearchSource.SourceType.WEB,
            name="Supporting website",
            url="https://example.com/research",
        )
        item = ResearchItem.objects.create(
            source=source,
            title="Supporting evidence",
            url="https://example.com/research",
            raw_content="Evidence about customer time management.",
        )
        web_service_class.return_value.collect_for_session.return_value = [item]

        analyzer_class.return_value.analyze.return_value = {
            "summary": "Audience research summary.",
            "findings": [
                {
                    "finding_type": "problem",
                    "topic": "Time management",
                    "finding": "The audience struggles to manage time.",
                    "audience": "Small business owners",
                    "why_it_matters": "They need simpler workflows.",
                    "limitations": "Based on limited evidence.",
                    "related_questions": ["How can tasks be automated?"],
                    "content_opportunities": ["A productivity guide"],
                    "evidence": "Repeated audience feedback.",
                    "evidence_item_ids": [item.pk],
                    "confidence": "high",
                    "importance": 8,
                }
            ],
        }

        run = ResearchRunService().execute(self.session)

        from research.models import ResearchFinding

        finding = ResearchFinding.objects.get(run=run)

        self.assertEqual(finding.topic, "Time management")
        self.assertEqual(finding.confidence, "high")
        self.assertEqual(finding.importance, 8)
        self.assertEqual(
            finding.related_questions,
            ["How can tasks be automated?"],
        )
        self.assertEqual(run.findings.count(), 1)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_analyzer_failure_marks_run_failed(
        self, web_service_class, analyzer_class
    ):
        web_service_class.return_value.collect_for_session.return_value = []
        analyzer_class.return_value.analyze.side_effect = RuntimeError(
            "Simulated analyzer failure"
        )

        with self.assertRaisesMessage(
            RuntimeError,
            "Simulated analyzer failure",
        ):
            ResearchRunService().execute(self.session)

        self.session.refresh_from_db()
        run = ResearchRun.objects.get(session=self.session)

        self.assertEqual(run.status, ResearchRun.Status.FAILED)
        self.assertEqual(
            run.stage,
            ResearchRun.Stage.FAILED,
        )
        self.assertEqual(
            run.error_message,
            "Research could not be completed due to an unexpected error. "
            "Please try again.",
        )
        self.assertEqual(
            self.session.status,
            ResearchSession.Status.FAILED,
        )
        self.assertIsNotNone(run.completed_at)

    def test_each_run_keeps_its_recorded_depth(self):
        first_run = ResearchRun.objects.create(
            session=self.session,
            depth=ResearchSession.Depth.QUICK,
        )

        self.session.depth = ResearchSession.Depth.DEEP
        self.session.save(update_fields=["depth"])

        first_run.refresh_from_db()

        second_run = ResearchRun.objects.create(
            session=self.session,
            depth=self.session.depth,
        )

        self.assertEqual(first_run.depth, ResearchSession.Depth.QUICK)
        self.assertEqual(second_run.depth, ResearchSession.Depth.DEEP)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_partial_findings_are_rolled_back_when_a_run_fails(
        self,
        web_service_class,
        analyzer_class,
    ):
        source = ResearchSource.objects.create(
            session=self.session,
            source_type=ResearchSource.SourceType.WEB,
            name="Rollback evidence",
            url="https://example.com/rollback",
        )
        item = ResearchItem.objects.create(
            source=source,
            title="Rollback evidence",
            url="https://example.com/rollback",
            raw_content="Evidence used to test rollback.",
        )
        web_service_class.return_value.collect_for_session.return_value = [item]
        analyzer_class.return_value.analyze.return_value = {
            "summary": "This summary must not be saved.",
            "findings": [
                {
                    "finding_type": "problem",
                    "topic": "First finding",
                    "finding": "A valid first finding.",
                    "evidence_item_ids": [item.pk],
                    "confidence": "high",
                    "importance": 7,
                },
                {
                    "finding_type": "problem",
                    "topic": "Broken finding",
                    # Missing required "finding" value triggers a write error.
                    "evidence_item_ids": [item.pk],
                    "confidence": "medium",
                    "importance": 5,
                },
            ],
        }

        with self.assertRaises(KeyError):
            ResearchRunService().execute(self.session)

        self.session.refresh_from_db()
        run = ResearchRun.objects.get(session=self.session)

        self.assertEqual(run.status, ResearchRun.Status.FAILED)
        self.assertEqual(run.findings.count(), 0)
        self.assertEqual(self.session.summary, "")

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_service_rejects_findings_without_run_evidence(
        self, web_service_class, analyzer_class
    ):
        web_service_class.return_value.collect_for_session.return_value = []
        analyzer_class.return_value.analyze.return_value = {
            "summary": "Unsupported finding summary.",
            "findings": [
                {
                    "finding_type": "problem",
                    "topic": "Unsupported claim",
                    "finding": "This claim has no supporting source.",
                    "confidence": "low",
                    "importance": 3,
                    "evidence_item_ids": [],
                }
            ],
        }

        with self.assertRaisesMessage(
            ValueError,
            "A research finding must link to supporting evidence from this run.",
        ):
            ResearchRunService().execute(self.session)

        run = ResearchRun.objects.get(session=self.session)
        self.assertEqual(run.status, ResearchRun.Status.FAILED)
        self.assertEqual(run.findings.count(), 0)

    def test_invalid_depth_is_not_a_valid_choice(self):
        valid_depths = ResearchSession.Depth.values

        self.assertIn(ResearchSession.Depth.QUICK, valid_depths)
        self.assertIn(ResearchSession.Depth.STANDARD, valid_depths)
        self.assertIn(ResearchSession.Depth.DEEP, valid_depths)
        self.assertNotIn("ultra", valid_depths)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_finding_links_to_one_supporting_source(
        self, web_service_class, analyzer_class
    ):
        source = ResearchSource.objects.create(
            session=self.session,
            source_type="web",
            name="Test source",
            url="https://example.com/source-one",
        )

        item = ResearchItem.objects.create(
            source=source,
            title="Source one",
            url="https://example.com/source-one",
            raw_content="Evidence about audience problems.",
        )

        web_service_class.return_value.collect_for_session.return_value = [
            item
        ]

        analyzer_class.return_value.analyze.return_value = {
            "summary": "Test summary",
            "findings": [
                {
                    "finding_type": "problem",
                    "topic": "Audience problems",
                    "finding": "The audience struggles with repetitive tasks.",
                    "audience": "Small business owners",
                    "why_it_matters": "Automation may save time.",
                    "limitations": "",
                    "related_questions": [],
                    "content_opportunities": [],
                    "evidence": "Source one supports this finding.",
                    "evidence_item_ids": [item.pk],
                    "confidence": "high",
                    "importance": 8,
                }
            ],
        }

        run = ResearchRunService().execute(self.session)
        finding = ResearchFinding.objects.get(run=run)

        self.assertQuerySetEqual(
            finding.supporting_items.order_by("pk"),
            [item],
            transform=lambda obj: obj,
        )
        self.assertEqual(finding.research_item, item)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_finding_links_to_multiple_supporting_sources(
        self, web_service_class, analyzer_class
    ):
        source_one = ResearchSource.objects.create(
            session=self.session,
            source_type="web",
            name="Source one",
            url="https://example.com/source-one",
        )
        source_two = ResearchSource.objects.create(
            session=self.session,
            source_type="web",
            name="Source two",
            url="https://example.com/source-two",
        )

        item_one = ResearchItem.objects.create(
            source=source_one,
            title="Source one",
            url="https://example.com/source-one",
            raw_content="First supporting evidence.",
        )
        item_two = ResearchItem.objects.create(
            source=source_two,
            title="Source two",
            url="https://example.com/source-two",
            raw_content="Second supporting evidence.",
        )

        web_service_class.return_value.collect_for_session.return_value = [
            item_one,
            item_two,
        ]

        analyzer_class.return_value.analyze.return_value = {
            "summary": "Test summary",
            "findings": [
                {
                    "finding_type": "trend",
                    "topic": "Repeated pattern",
                    "finding": "Both sources describe the same pattern.",
                    "audience": "Small business owners",
                    "why_it_matters": "The pattern may deserve attention.",
                    "limitations": "",
                    "related_questions": [],
                    "content_opportunities": [],
                    "evidence": "Both sources support this finding.",
                    "evidence_item_ids": [item_one.pk, item_two.pk],
                    "confidence": "high",
                    "importance": 8,
                }
            ],
        }

        run = ResearchRunService().execute(self.session)
        finding = ResearchFinding.objects.get(run=run)

        self.assertSetEqual(
            set(finding.supporting_items.values_list("pk", flat=True)),
            {item_one.pk, item_two.pk},
        )
        self.assertEqual(finding.research_item, item_one)

    @patch("research.services.run.ResearchAnalyzer")
    @patch("research.services.run.WebResearchService")
    def test_gemini_503_marks_run_failed_with_friendly_message(
        self, web_service_class, analyzer_class
    ):
        from google.genai import errors

        web_service_class.return_value.collect_for_session.return_value = []

        analyzer_class.return_value.analyze.side_effect = errors.ServerError(
            503,
            {"error": {"message": "Temporarily unavailable"}},
        )

        with self.assertRaises(errors.ServerError):
            ResearchRunService().execute(self.session)

        self.session.refresh_from_db()
        run = ResearchRun.objects.get(session=self.session)

        self.assertEqual(run.status, ResearchRun.Status.FAILED)
        self.assertEqual(run.stage, ResearchRun.Stage.FAILED)
        self.assertIn("temporarily unavailable", run.error_message.lower())
        self.assertEqual(self.session.status, ResearchSession.Status.FAILED)
        self.assertIsNotNone(run.completed_at)


class ResearchAnalyzerValidationTests(TestCase):
    def setUp(self):
        self.analyzer = ResearchAnalyzer()

    def valid_finding(self, **overrides):
        finding = {
            "finding_type": "problem",
            "topic": "Time management",
            "finding": "The audience struggles with time management.",
            "audience": "Small business owners",
            "why_it_matters": "This affects productivity.",
            "limitations": "",
            "related_questions": [],
            "content_opportunities": [],
            "evidence": "Test evidence.",
            "evidence_item_ids": [1],
            "confidence": "high",
            "importance": 8,
        }
        finding.update(overrides)
        return finding

    def test_rejects_evidence_id_not_supplied(self):
        result = {
            "summary": "Test summary",
            "findings": [
                self.valid_finding(evidence_item_ids=[999])
            ],
        }

        with self.assertRaisesMessage(
            ValueError,
            "A finding references evidence that was not supplied.",
        ):
            self.analyzer._validate_result(
                result,
                finding_limit=12,
                allowed_item_ids={1, 2},
            )

    def test_rejects_finding_without_supporting_evidence(self):
        result = {
            "summary": "Test summary",
            "findings": [
                self.valid_finding(evidence_item_ids=[])
            ],
        }

        with self.assertRaisesMessage(
            ValueError,
            "A finding must include at least one supporting evidence item.",
        ):
            self.analyzer._validate_result(
                result,
                finding_limit=12,
                allowed_item_ids={1, 2},
            )

    def test_rejects_malformed_finding(self):
        result = {
            "summary": "Test summary",
            "findings": ["not a finding dictionary"],
        }

        with self.assertRaisesMessage(
            ValueError,
            "Invalid finding returned by AI.",
        ):
            self.analyzer._validate_result(
                result,
                finding_limit=12,
                allowed_item_ids={1, 2},
            )

    @patch("research.services.analyzer.get_ai_provider")
    def test_analyze_returns_validated_result(self, provider_factory):
        from types import SimpleNamespace
        import json

        item = SimpleNamespace(
            pk=1,
            metadata={"score": 10},
            raw_content="Evidence about small business productivity.",
            title="Research evidence",
            url="https://example.com/research",
        )

        session = SimpleNamespace(
            depth="standard",
            title="Small Business Productivity Research",
            research_brief=(
                "Identify evidence-backed productivity challenges "
                "facing small businesses."
            ),
        )

        expected_result = {
            "summary": "Test summary",
            "findings": [
                self.valid_finding(),
            ],
        }

        provider = provider_factory.return_value
        provider.generate_text.return_value = json.dumps(expected_result)

        analyzer = ResearchAnalyzer()
        result = analyzer.analyze(session=session, items=[item])

        self.assertEqual(result, expected_result)
        provider.generate_text.assert_called_once()


@override_settings(TAVILY_API_KEY="test-key", AGENT_REACH_API_URL="")
class ResearchRetryReuseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="research_retry_reuse_user",
            password="test-password",
        )
        self.session = ResearchSession.objects.create(
            created_by=self.user,
            title="Retry-safe research",
            research_brief="Understand the market.",
            depth=ResearchSession.Depth.QUICK,
        )
        self.source = ResearchSource.objects.create(
            session=self.session,
            source_type=ResearchSource.SourceType.WEB,
            name="General web research",
        )
        self.run = ResearchRun.objects.create(
            session=self.session,
            provider="gemini",
            depth=ResearchSession.Depth.QUICK,
            status=ResearchRun.Status.PENDING,
            queries=["first research angle", "second research angle"],
            search_count=2,
            completed_queries=["first research angle"],
            tavily_request_count=1,
        )
        self.first_item = ResearchItem.objects.create(
            source=self.source,
            title="Previously collected evidence",
            url="https://example.com/first",
            raw_content="Previously collected evidence content.",
            metadata={"research_query": "first research angle"},
        )
        ResearchRunItem.objects.create(
            run=self.run,
            item=self.first_item,
        )

    def test_existing_source_item_is_linked_to_run_without_duplicate_item(self):
        existing_item = ResearchItem.objects.create(
            source=self.source,
            title="Existing shared evidence",
            url="https://example.com/shared-existing",
            raw_content="Existing evidence content.",
        )
        service = WebResearchService.__new__(WebResearchService)

        with patch.object(
            service,
            "search",
            return_value=[
                {
                    "title": "Existing shared evidence",
                    "url": existing_item.url,
                    "raw_content": "Existing evidence content.",
                    "published_at": None,
                    "metadata": {},
                }
            ],
        ):
            items = service.collect_for_session(self.session, self.run)

        self.assertEqual(
            [item.pk for item in items],
            [self.first_item.pk, existing_item.pk],
        )
        self.assertEqual(
            ResearchItem.objects.filter(url=existing_item.url).count(),
            1,
        )
        self.assertTrue(
            ResearchRunItem.objects.filter(
                run=self.run,
                item=existing_item,
            ).exists()
        )
        self.assertEqual(self.run.result_count, 2)

    def test_retry_reuses_saved_plan_and_only_searches_incomplete_angles(self):
        service = WebResearchService()
        service.client = Mock()
        service.client.search.return_value = {"results": [{
            "title": "New evidence",
            "url": "https://example.com/second",
            "raw_content": "New evidence content.",
            "score": 0.9,
        }]}
        with patch("research.services.web.ResearchPlanner") as planner_mock:
            items = service.collect_for_session(self.session, self.run)

        planner_mock.assert_not_called()
        service.client.search.assert_called_once()
        options = service.client.search.call_args.kwargs
        self.assertEqual(options["query"], "second research angle")
        self.assertEqual(options["max_results"], 3)
        self.run.refresh_from_db()
        self.assertEqual(
            self.run.completed_queries,
            ["first research angle", "second research angle"],
        )
        self.assertEqual(len(items), 2)
        self.assertEqual(self.run.tavily_request_count, 2)
        self.assertEqual(
            {item.pk for item in items},
            {self.first_item.pk, self.run.run_items.get(
                item__url="https://example.com/second"
            ).item_id},
        )
