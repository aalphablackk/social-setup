from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings

from research.services.agent_reach import AgentReachService, AgentReachUnavailable


@override_settings(
    AGENT_REACH_API_URL="https://research-worker.example/",
    AGENT_REACH_API_TOKEN="worker-secret",
    AGENT_REACH_ENABLED_CHANNELS=["web", "github"],
)
class AgentReachAdapterTests(SimpleTestCase):
    @patch("research.services.agent_reach.requests.post")
    def test_search_normalizes_results_and_sends_only_configured_channels(self, post):
        response = Mock()
        response.json.return_value = {
            "results": [{
                "title": "Example source",
                "url": "https://example.com/article",
                "content": "Evidence text",
                "platform": "web",
                "author": "Publisher",
                "published_at": "2026-12-01T10:00:00Z",
                "retrieved_at": "2026-12-18T10:00:00Z",
                "provenance": "agent-reach:web",
            }],
            "channel_status": {"web": "ok", "github": "ok"},
        }
        post.return_value = response

        service = AgentReachService()
        results = service.search("test query", max_results=4)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["metadata"]["collector"], "agent_reach")
        self.assertEqual(results[0]["metadata"]["source_platform"], "web")
        self.assertEqual(service.channel_status["github"], "ok")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer worker-secret")
        self.assertEqual(post.call_args.kwargs["json"]["channels"], ["web", "github"])

    @patch("research.services.agent_reach.requests.post")
    def test_invalid_urls_are_not_saved_as_evidence(self, post):
        response = Mock()
        response.json.return_value = {
            "results": [{"title": "bad", "url": "javascript:alert(1)", "content": "x"}]
        }
        post.return_value = response
        self.assertEqual(AgentReachService().search("query"), [])

    @patch("research.services.agent_reach.requests.post")
    def test_link_without_usable_text_allows_fallback(self, post):
        post.return_value.json.return_value = {"results": [
            {"url": "https://example.com/blank", "content": "   "},
            {"url": "https://example.com/missing"},
        ]}
        self.assertEqual(AgentReachService().search("query"), [])

    @override_settings(AGENT_REACH_API_URL="")
    def test_worker_url_is_required(self):
        with self.assertRaises(AgentReachUnavailable):
            AgentReachService()
