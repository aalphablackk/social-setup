import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from research.services.analyzer import ResearchAnalyzer


def _finding_result(item_id):
    return json.dumps(
        {
            "summary": "Evidence-backed summary.",
            "findings": [
                {
                    "finding_type": "problem",
                    "topic": "Customer onboarding",
                    "finding": "New customers struggle with onboarding.",
                    "audience": "New customers",
                    "why_it_matters": "Onboarding affects activation.",
                    "limitations": "",
                    "related_questions": [],
                    "content_opportunities": [],
                    "evidence": "The source describes onboarding friction.",
                    "evidence_item_ids": [item_id],
                    "confidence": "medium",
                    "importance": 6,
                }
            ],
        }
    )


class ResearchAnalyzerEvidenceSelectionTests(SimpleTestCase):
    @patch("research.services.analyzer.get_ai_provider")
    def test_empty_high_ranked_results_do_not_exclude_usable_evidence(
        self,
        provider_factory,
    ):
        provider = Mock()
        provider.generate_text.return_value = _finding_result(7)
        provider_factory.return_value = provider
        analyzer = ResearchAnalyzer(provider_name="gemini")

        session = SimpleNamespace(
            title="Onboarding research",
            research_brief="Understand customer onboarding friction.",
            depth="quick",
        )
        items = [
            SimpleNamespace(
                pk=index,
                title=f"Empty result {index}",
                url=f"https://example.com/empty-{index}",
                raw_content="   ",
                metadata={"score": 1.0 - index / 10},
                published_at=None,
                collected_at=None,
                source=SimpleNamespace(name="Example"),
            )
            for index in range(1, 7)
        ]
        items.append(
            SimpleNamespace(
                pk=7,
                title="Usable onboarding research",
                url="https://example.com/onboarding",
                raw_content="Customers report difficulty completing setup.",
                metadata={"score": 0.01},
                published_at=None,
                collected_at=None,
                source=SimpleNamespace(name="Example"),
            )
        )

        result = analyzer.analyze(session=session, items=items)

        self.assertEqual(len(result["findings"]), 1)
        prompt = provider.generate_text.call_args.args[0]
        self.assertIn('"item_id": 7', prompt)
        self.assertIn("Customers report difficulty completing setup.", prompt)
        self.assertNotIn('"item_id": 1', prompt)

    @patch("research.services.analyzer.get_ai_provider")
    def test_rejects_collection_with_no_usable_content(self, provider_factory):
        provider = Mock()
        provider_factory.return_value = provider
        analyzer = ResearchAnalyzer(provider_name="gemini")

        session = SimpleNamespace(
            title="Onboarding research",
            research_brief="Understand customer onboarding friction.",
            depth="quick",
        )
        items = [
            SimpleNamespace(
                pk=1,
                title="Empty result",
                url="https://example.com/empty",
                raw_content=" ",
                metadata={"score": 1.0},
                published_at=None,
                collected_at=None,
                source=SimpleNamespace(name="Example"),
            )
        ]

        with self.assertRaisesMessage(
            ValueError,
            "The collected research does not contain usable content.",
        ):
            analyzer.analyze(session=session, items=items)

        provider.generate_text.assert_not_called()
