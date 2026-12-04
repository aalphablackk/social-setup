from django.conf import settings
from urllib.parse import urlparse
from tavily import TavilyClient

from research.models import ResearchItem, ResearchRunItem
from research.services.planner import ResearchPlanner


class WebResearchService:
    """
    Handles web research for Workbeam.

    The rest of Workbeam should interact with this service
    instead of calling Tavily directly.
    """

    DEPTH_SETTINGS = {
        "quick": {
            "max_queries": 2,
            "results_per_query": 3,
        },
        "standard": {
            "max_queries": 5,
            "results_per_query": 5,
        },
        "deep": {
            "max_queries": 8,
            "results_per_query": 5,
        },
    }

    def __init__(self):
        api_key = settings.TAVILY_API_KEY

        if not api_key:
            raise ValueError(
                "TAVILY_API_KEY is not configured."
            )

        self.client = TavilyClient(api_key=api_key)

    def search(self, query, max_results=5, include_domains=None):
        """
        Search the web and return normalized research results.
        """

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

        response = self.client.search(**search_options)

        results = []

        for result in response.get("results", []):
            results.append(
                {
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "raw_content": (
                        result.get("raw_content", "")
                        or result.get("content", "")
                    ),
                    "published_at": result.get("published_date"),
                    "metadata": {
                        "score": result.get("score"),
                    },
                }
            )

        return results

    @staticmethod
    def _domain_from_url(url):
        hostname = urlparse(url).hostname
        if not hostname:
            return None
        return hostname.lower().removeprefix("www.")

    def collect_for_session(self, session, run):
        sources = list(
            session.sources.filter(
                source_type="web",
                is_active=True,
            )
        )

        if not sources:
            raise ValueError(
                "No Web research source has been added to this session."
            )

        source_by_domain = {}
        for source in sources:
            if source.url:
                domain = self._domain_from_url(source.url)
                if domain:
                    source_by_domain.setdefault(domain, source)

        # A source without a URL represents a general web search. If the
        # user added only website sources, restrict Tavily to those domains.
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

        planner = ResearchPlanner()

        queries = planner.plan(session)
        queries = queries[:max_queries]

        # Preserve the exact queries used by this run.
        run.queries = queries
        run.search_count = len(queries)
        run.save(
            update_fields=[
                "queries",
                "search_count",
            ]
        )

        saved_items = []
        seen_urls = set()

        for query in queries:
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

                if not url:
                    continue

                if url in seen_urls:
                    continue

                seen_urls.add(url)

                result_domain = self._domain_from_url(url)
                result_source = (
                    source_by_domain.get(result_domain)
                    or general_source
                    or sources[0]
                )

                item = ResearchItem.objects.filter(
                    source=result_source,
                    url=url,
                ).first()

                if not item:
                    item = ResearchItem.objects.create(
                        source=result_source,
                        title=result.get("title", ""),
                        url=url,
                        raw_content=result.get("raw_content", ""),
                        published_at=result.get("published_at"),
                        metadata={
                            **result.get("metadata", {}),
                            "research_query": query,
                        },
                    )

                ResearchRunItem.objects.get_or_create(
                    run=run,
                    item=item,
                )

                saved_items.append(item)

        run.result_count = len(saved_items)

        run.save(
            update_fields=[
                "result_count",
            ]
        )

        return saved_items