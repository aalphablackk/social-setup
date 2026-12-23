"""Authenticated HTTP adapter for the separately hosted Agent Reach worker.

The worker wraps the Agent Reach CLI and returns normalized JSON. Workbeam
never executes shell commands, imports browser sessions, or accepts cookies.
"""
import logging
from urllib.parse import urljoin, urlparse

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class AgentReachUnavailable(RuntimeError):
    pass


class AgentReachService:
    DEFAULT_CHANNELS = ("web", "github", "youtube", "bilibili", "v2ex")

    def __init__(self):
        self.base_url = getattr(settings, "AGENT_REACH_API_URL", "").strip()
        self.token = getattr(settings, "AGENT_REACH_API_TOKEN", "")
        self.timeout = max(5, min(int(getattr(settings, "AGENT_REACH_TIMEOUT_SECONDS", 45)), 120))
        if not self.base_url:
            raise AgentReachUnavailable("Agent Reach worker URL is not configured.")
        parsed = urlparse(self.base_url)
        if parsed.scheme != "https" and parsed.hostname not in ("localhost", "127.0.0.1"):
            raise AgentReachUnavailable("Agent Reach worker must use HTTPS.")
        if not self.token:
            raise AgentReachUnavailable("Agent Reach worker authentication token is not configured.")

    def search(self, query, max_results=5, include_domains=None):
        channels = getattr(settings, "AGENT_REACH_ENABLED_CHANNELS", self.DEFAULT_CHANNELS)
        if isinstance(channels, str):
            channels = [value.strip() for value in channels.split(",") if value.strip()]
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        response = requests.post(
            urljoin(self.base_url.rstrip("/") + "/", "v1/search"),
            headers=headers,
            json={
                "query": query,
                "limit": max(1, min(int(max_results), 20)),
                "channels": list(channels),
                "include_domains": include_domains or [],
            },
            timeout=(8, self.timeout),
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise AgentReachUnavailable("Agent Reach worker returned an invalid response.")
        raw_channel_status = payload.get("channel_status", {})
        self.channel_status = (
            {str(key)[:80]: str(value)[:80] for key, value in raw_channel_status.items()}
            if isinstance(raw_channel_status, dict) else {}
        )
        results = []
        for entry in payload["results"]:
            if not isinstance(entry, dict):
                continue
            url = entry.get("url")
            title = entry.get("title") or ""
            content = entry.get("content") or entry.get("excerpt") or ""
            if not isinstance(content, str) or not content.strip():
                # A link alone cannot support analysis. Allow the query to fall back.
                continue
            parsed_url = urlparse(url) if isinstance(url, str) else None
            if not parsed_url or parsed_url.scheme not in ("https", "http") or not parsed_url.hostname:
                continue
            results.append({
                "title": str(title)[:500],
                "url": url[:1000],
                "raw_content": str(content)[:50000],
                "published_at": entry.get("published_at"),
                "metadata": {
                    "collector": "agent_reach",
                    "source_platform": str(entry.get("platform") or entry.get("source") or "web")[:80],
                    "author": str(entry.get("author") or "")[:255],
                    "retrieved_at": str(entry.get("retrieved_at") or "")[:80],
                    "provenance": str(entry.get("provenance") or "agent_reach_worker")[:500],
                },
            })
        return results
