import logging
from datetime import date, datetime, time, timezone as datetime_timezone
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from tavily import TavilyClient

from research.services.agent_reach import AgentReachService

from research.models import ResearchItem, ResearchRunItem, ResearchSource
from research.services.planner import ResearchPlanner


logger = logging.getLogger(__name__)


class WebResearchService:
    """
    Searches the public web and stores evidence for a research run.

    A general web source is created automatically when the user has not
    added any website sources. Website sources are optional search filters.
    """

    DEPTH_SETTINGS = {
        "quick": {"max_queries": 2, "results_per_query": 3},
        "standard": {"max_queries": 5, "results_per_query": 5},
        "deep": {"max_queries": 8, "results_per_query": 5},
    }

    def __init__(self):
        self.client = None
        self.agent_reach = None
        self.collection_status = {"agent_reach": "not_attempted", "tavily": "not_attempted"}

    def _tavily_client(self):
        api_key = getattr(settings, "TAVILY_API_KEY", "")
        if not api_key:
            raise ValueError("TAVILY_API_KEY is not configured and Agent Reach returned no usable evidence.")
        if self.client is None:
            self.client = TavilyClient(api_key=api_key)
        return self.client

    def search(self, query, max_results=5, include_domains=None):
        """Search the web and return results in Workbeam's evidence format."""
        search_options = {
            "query": query,
            "search_depth": "advanced",
            "max_results": max_results,
            "include_answer": False,
            "include_raw_content": True,
        }
        if include_domains:
            search_options["include_domains"] = include_domains
            search_options["include_domains_mode"] = "restrict"

        response = self._tavily_client().search(**search_options)
        results = []

        for result in response.get("results", []):
            results.append({
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "raw_content": (
                    result.get("raw_content", "")
                    or result.get("content", "")
                ),
                "published_at": result.get("published_date"),
                "metadata": {"score": result.get("score"), "collector": "tavily"},
            })

        return results

    @staticmethod
    def _parse_published_at(value):
        """Convert known date formats without failing the whole research run."""
        if isinstance(value, datetime):
            if timezone.is_naive(value):
                return timezone.make_aware(value, datetime_timezone.utc)
            return value

        if isinstance(value, date):
            return datetime.combine(
                value,
                time.min,
                tzinfo=datetime_timezone.utc,
            )

        if not isinstance(value, str) or not value.strip():
            return None

        parsed_datetime = parse_datetime(value.strip())
        if parsed_datetime:
            if timezone.is_naive(parsed_datetime):
                return timezone.make_aware(
                    parsed_datetime,
                    datetime_timezone.utc,
                )
            return parsed_datetime

        parsed_date = parse_date(value.strip())
        if parsed_date:
            return datetime.combine(
                parsed_date,
                time.min,
                tzinfo=datetime_timezone.utc,
            )

        return None

    @staticmethod
    def _domain_from_url(url):
        hostname = urlparse(url).hostname
        if not hostname:
            return None
        return hostname.lower().removeprefix("www.")

    @staticmethod
    def _source_for_domain(domain, source_by_domain):
        if not domain:
            return None
        if domain in source_by_domain:
            return source_by_domain[domain]

        # A source for example.com can also represent www.example.com or
        # another subdomain returned by the search provider.
        for source_domain, source in source_by_domain.items():
            if domain.endswith(f".{source_domain}"):
                return source
        return None

    def _get_active_sources(self, session):
        sources = list(
            session.sources.filter(
                source_type=ResearchSource.SourceType.WEB,
                is_active=True,
            )
        )

        if not sources:
            # General web research should work without extra setup.
            general_source = ResearchSource.objects.create(
                session=session,
                source_type=ResearchSource.SourceType.WEB,
                name="General web research",
            )
            sources = [general_source]

        return sources

    def collect_for_session(self, session, run):
        # Keep compatibility with callers/tests that construct this service
        # via __new__ and bypass __init__.
        if not hasattr(self, "agent_reach"):
            self.agent_reach = None
        if not hasattr(self, "collection_status"):
            self.collection_status = {
                "agent_reach": "not_attempted",
                "tavily": "not_attempted",
            }

        sources = self._get_active_sources(session)

        source_by_domain = {}
        for source in sources:
            if source.url:
                domain = self._domain_from_url(source.url)
                if domain:
                    source_by_domain.setdefault(domain, source)

        general_source = next(
            (source for source in sources if not source.url),
            None,
        )
        include_domains = list(source_by_domain)

        depth_settings = self.DEPTH_SETTINGS.get(
            session.depth,
            self.DEPTH_SETTINGS["standard"],
        )
        max_queries = depth_settings["max_queries"]
        results_per_query = depth_settings["results_per_query"]

        # The planner and analyzer must use the same provider for this run.
        if run.queries:
            # Reuse the saved plan after a transient failure. Replanning would
            # spend another AI request and could change the research scope.
            queries = run.queries[:max_queries]
        else:
            planner = ResearchPlanner(
                provider_name=run.provider,
                research_run=run,
            )
            queries = planner.plan(session)[:max_queries]
            run.queries = queries
            run.search_count = len(queries)
            run.save(update_fields=["queries", "search_count"])

        completed_queries = set(run.completed_queries or [])
        saved_items = list(
            ResearchItem.objects.filter(research_runs__run=run).distinct()
        )
        saved_item_ids = {item.pk for item in saved_items}
        seen_urls = {item.url for item in saved_items if item.url}

        for query in queries:
            if query in completed_queries:
                continue

            # Agent Reach is the primary collector. Tavily is the explicit fallback.
            results = []
            try:
                if self.agent_reach is None:
                    self.agent_reach = AgentReachService()
                results = self.agent_reach.search(
                    query,
                    max_results=results_per_query,
                    include_domains=include_domains if include_domains and not general_source else None,
                )
                self.collection_status["agent_reach"] = "available" if results else "no_results"
                self.collection_status["channels"] = getattr(self.agent_reach, "channel_status", {})
            except Exception as exc:
                self.collection_status["agent_reach"] = "unavailable"
                logger.warning("Agent Reach collection unavailable (%s).", type(exc).__name__)

            if results:
                self.collection_status["primary_source"] = "agent_reach"
            else:
                self.collection_status["tavily"] = "used_as_fallback"
                run.tavily_request_count += 1
                run.save(update_fields=["tavily_request_count"])
                if include_domains and not general_source:
                    results = self.search(
                        query,
                        max_results=results_per_query,
                        include_domains=include_domains,
                    )
                else:
                    results = self.search(
                        query,
                        max_results=results_per_query,
                    )

            for result in results:
                url = result.get("url")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                result_domain = self._domain_from_url(url)
                result_source = (
                    self._source_for_domain(result_domain, source_by_domain)
                    or general_source
                    or sources[0]
                )

                item = ResearchItem.objects.filter(
                    source=result_source,
                    url=url,
                ).first()

                if item is None:
                    metadata = dict(result.get("metadata") or {})
                    metadata["research_query"] = query
                    raw_published_at = result.get("published_at")
                    published_at = self._parse_published_at(
                        raw_published_at
                    )
                    if raw_published_at and published_at is None:
                        metadata["published_date_raw"] = str(
                            raw_published_at
                        )

                    item = ResearchItem.objects.create(
                        source=result_source,
                        title=result.get("title", ""),
                        url=url,
                        raw_content=result.get("raw_content", ""),
                        published_at=published_at,
                        metadata=metadata,
                    )

                ResearchRunItem.objects.get_or_create(
                    run=run,
                    item=item,
                )
                if item.pk not in saved_item_ids:
                    saved_items.append(item)
                    saved_item_ids.add(item.pk)

            # Mark a query complete only after all its returned evidence has
            # been persisted. Empty-result searches are also remembered.
            completed_queries.add(query)
            run.completed_queries = [
                saved_query
                for saved_query in queries
                if saved_query in completed_queries
            ]
            run.save(update_fields=["completed_queries"])

        run.result_count = len(saved_items)
        run.collection_status = dict(self.collection_status)
        run.save(update_fields=["result_count", "collection_status"])
        return saved_items
