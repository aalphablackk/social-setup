import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from research.services.planner import ResearchPlanner


class ResearchPlannerTests(SimpleTestCase):
    def make_session(self, depth="standard"):
        return SimpleNamespace(
            title="Customer research",
            research_brief="Understand customer needs and buying concerns.",
            depth=depth,
            mode="independent",
            Mode=SimpleNamespace(CONNECTED="connected"),
            brand=None,
        )

    @patch("research.services.planner.get_ai_provider")
    def test_uses_the_provider_selected_for_the_run(self, provider_factory):
        provider = provider_factory.return_value
        provider.generate_text.return_value = json.dumps({
            "queries": [
                "customer needs for small business software",
                "common buying objections for small business software",
            ]
        })

        planner = ResearchPlanner(provider_name="gemini")
        queries = planner.plan(self.make_session())

        provider_factory.assert_called_once_with("gemini")
        provider.generate_text.assert_called_once()
        self.assertEqual(len(queries), 2)
        self.assertNotEqual(queries[0].casefold(), queries[1].casefold())

    @patch("research.services.planner.get_ai_provider")
    def test_removes_duplicate_queries_without_adding_filler(self, provider_factory):
        provider = provider_factory.return_value
        provider.generate_text.return_value = json.dumps({
            "queries": [
                "customer needs for small businesses",
                " Customer needs for small businesses ",
                "customer buying objections",
            ]
        })

        queries = ResearchPlanner().plan(self.make_session())

        self.assertEqual(
            queries,
            [
                "customer needs for small businesses",
                "customer buying objections",
            ],
        )

    @patch("research.services.planner.get_ai_provider")
    def test_rejects_invalid_planner_json(self, provider_factory):
        provider_factory.return_value.generate_text.return_value = "not json"

        with self.assertRaisesMessage(
            ValueError,
            "The AI returned invalid research plan JSON.",
        ):
            ResearchPlanner().plan(self.make_session())

    @patch("research.services.planner.get_ai_provider")
    def test_current_year_is_added_only_for_current_research_terms(
        self, provider_factory
    ):
        provider_factory.return_value.generate_text.return_value = json.dumps({
            "queries": [
                "latest market trends for independent retailers",
                "history of independent retail associations",
            ]
        })

        from django.utils import timezone

        current_year = timezone.now().year
        queries = ResearchPlanner().plan(self.make_session())

        self.assertIn(str(current_year), queries[0])
        self.assertNotIn(str(current_year), queries[1])

    @patch("research.services.planner.get_ai_provider")
    def test_ai_keyword_alone_does_not_force_current_year(self, provider_factory):
        provider_factory.return_value.generate_text.return_value = json.dumps({
            "queries": [
                "history of AI research and early expert systems",
                "latest AI tools for small business marketing",
            ]
        })

        from django.utils import timezone

        current_year = str(timezone.now().year)
        queries = ResearchPlanner().plan(self.make_session())

        self.assertNotIn(current_year, queries[0])
        self.assertIn(current_year, queries[1])

    @patch("research.services.planner.get_ai_provider")
    def test_preserves_years_explicitly_requested_in_research_brief(
        self,
        provider_factory,
    ):
        session = self.make_session()
        session.research_brief = (
            "Compare 2024 and 2025 social platform trends."
        )
        provider_factory.return_value.generate_text.return_value = json.dumps({
            "queries": [
                "social platform trends in 2024 and 2025",
            ]
        })

        queries = ResearchPlanner().plan(session)

        self.assertIn("2024", queries[0])
        self.assertIn("2025", queries[0])
        self.assertNotIn("2026", queries[0])
