import json
import re

from django.utils import timezone
from ai_providers.factory import get_ai_provider


class ResearchPlanner:
    """
    Turns a research brief into focused searches that cover different angles.
    """

    DEPTH_QUERY_LIMITS = {
        "quick": 2,
        "standard": 5,
        "deep": 8,
    }

    def __init__(self, provider_name=None, research_run=None):
        # Use the same provider selected for the research run.
        self.client = get_ai_provider(provider_name)
        self.research_run = research_run

    def plan(self, session):
        current_date = timezone.now().date()
        current_year = current_date.year
        query_limit = self.DEPTH_QUERY_LIMITS.get(
            session.depth,
            self.DEPTH_QUERY_LIMITS["standard"],
        )

        brand_context = ""
        if session.mode == session.Mode.CONNECTED and session.brand:
            brand = session.brand
            brand_context = f"""
Brand context:
Brand name: {brand.name}
Brand type: {brand.get_brand_type_display()}
Industry: {brand.industry}
Niche: {brand.niche}
Primary goal: {brand.get_primary_goal_display()}
Target audience: {brand.target_audience}
Platforms: {brand.platforms}
Additional information: {brand.additional_information}

Use this only to decide which research is relevant to the brand.
Brand details are not external evidence and must not be presented as facts
about the wider market.
"""

        prompt = f"""
You are the research planner for Workbeam.

Create {query_limit} useful web search queries for the research brief below.

CURRENT DATE: {current_date}
CURRENT YEAR: {current_year}

RESEARCH TITLE:
{session.title}

RESEARCH BRIEF:
{session.research_brief}

DEPTH:
{session.depth}

{brand_context}

RESEARCH COVERAGE:
Choose different angles that fit this topic. Do not force irrelevant angles.
Possible angles include:
- audience needs, problems and questions
- customer goals, desires and buying objections
- market size, demand and existing solutions
- trends and recent changes
- competitor products, positioning and activity
- gaps, unmet needs and practical opportunities
- useful topics people are already discussing

DEPTH:
- Quick: choose the two most useful and clearly different angles.
- Standard: cover several important angles with limited overlap.
- Deep: investigate a wider range of relevant angles.

QUERY RULES:
1. Each query must investigate a different question or angle.
2. Make queries specific enough to return useful evidence.
3. Search for evidence, not opinions or conclusions.
4. Do not assume a competitor, trend or customer problem exists.
5. Do not repeat the same search using slightly different words.
6. Use current-year wording only when the subject is time-sensitive.
7. Older sources may be useful for history or long-term comparisons.
8. Prefer authoritative sources and first-hand information when suitable.
9. Keep each query concise.
10. Return valid JSON only.

Return this exact shape:
{{
  "queries": [
    "first search query",
    "second search query"
  ]
}}
"""

        output = self.client.generate_text(
            prompt,
            task_type="research_planning",
            research_run=self.research_run,
        )
        if not output or not output.strip():
            raise ValueError("The research planner returned an empty response.")

        try:
            result = json.loads(output)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "The AI returned invalid research plan JSON."
            ) from exc

        queries = result.get("queries") if isinstance(result, dict) else None
        if not isinstance(queries, list):
            raise ValueError(
                "Research planner did not return a valid query list."
            )

        explicit_brief_years = set(
            re.findall(r"\b(?:19|20)\d{2}\b", session.research_brief)
        )
        cleaned_queries = []
        seen = set()
        for query in queries:
            if not isinstance(query, str):
                continue
            query = self._clean_query(
                query.strip(),
                current_year,
                preserve_years=explicit_brief_years,
            )
            if not query:
                continue
            normalized = " ".join(query.casefold().split())
            if normalized in seen:
                continue
            seen.add(normalized)
            cleaned_queries.append(
                self._apply_freshness(query, current_year)
            )

        if not cleaned_queries:
            raise ValueError(
                "Research planner returned no usable search queries."
            )

        # Do not invent filler queries if the planner returns fewer than asked.
        return cleaned_queries[:query_limit]

    def _clean_query(self, query, current_year, preserve_years=None):
        """Remove stale generated years, but preserve years in the user's brief."""
        preserve_years = preserve_years or set()
        for year in range(current_year - 3, current_year):
            if str(year) not in preserve_years:
                query = re.sub(rf"\b{year}\b", "", query)
        return re.sub(r"\s+", " ", query).strip()

    def _apply_freshness(self, query, current_year):
        """Add the current year only when a query clearly asks about current data."""
        current_terms = (
            "current", "latest", "recent", "trend", "trends", "demand",
            "hiring", "jobs", "job market", "market size", "market growth",
            "performance", "opportunities", "skills", "remote work",
            "price", "prices", "pricing", "regulation", "salary", "wages",
        )
        query_lower = query.lower()
        query_has_explicit_year = bool(
            re.search(r"\b(?:19|20)\d{2}\b", query)
        )
        if (
            any(
                re.search(rf"\b{re.escape(term)}\b", query_lower)
                for term in current_terms
            )
            and not query_has_explicit_year
        ):
            return f"{query} {current_year}"
        return query
