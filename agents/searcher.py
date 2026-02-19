"""
agents/searcher.py
------------------
SearcherAgent: Intelligently fetches real, current data from the web.

Two-phase approach:
  Phase 1 — LLM decomposes the topic into optimal search queries and
             predicts which domains are most authoritative for this topic.
  Phase 2 — Tavily executes those queries, prioritizing the authoritative
             domains the LLM identified, then fetches the top URLs directly
             for full page content (not just snippets).

This is fully dynamic — the LLM decides strategy per topic at runtime.
No URLs or domains are hardcoded anywhere.
"""

import os
import json
from tavily import TavilyClient
from agents.base_agent import BaseAgent
from groq import Groq
from message_bus import MessageBus


PLANNER_SYSTEM = """You are a Search Strategy Agent. Your job is to decompose a research topic
into the most effective web search queries possible, and identify which domains are most
likely to have authoritative, primary-source answers.

Think carefully:
- What exact page on the web would have the ground truth for this topic?
- What search queries would surface that page?
- Which domains publish primary data (not just commentary) on this topic?

Respond ONLY with valid JSON — no explanation, no markdown, no code fences. Example:
{
  "queries": ["query one", "query two", "query three"],
  "authoritative_domains": ["example.com", "docs.example.com"],
  "reasoning": "one sentence explaining your strategy"
}
"""


class SearcherAgent(BaseAgent):
    def __init__(self, client: Groq, bus: MessageBus):
        super().__init__(
            name="SearcherAgent",
            role="Dynamically plans and executes web searches to find authoritative primary sources",
            client=client,
            bus=bus,
        )
        self.tavily = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY"))

    def _plan_search(self, topic: str) -> dict:
        """Ask the LLM to plan the best search strategy for this specific topic."""
        response = self._call_llm(
            PLANNER_SYSTEM,
            f"Plan the optimal search strategy for this topic: {topic}",
            max_tokens=500,
        )
        # Strip markdown fences if model adds them despite instructions
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[1:])
        if cleaned.endswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[:-1])

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback: use raw topic as single query
            print(f"  [{self.name}] ⚠ Planner JSON parse failed, using fallback query.")
            return {
                "queries": [topic, f"{topic} 2025"],
                "authoritative_domains": [],
                "reasoning": "fallback — planner response was not valid JSON",
            }

    def _fetch_url(self, url: str) -> str:
        """Use Tavily to fetch the full content of a specific URL."""
        try:
            result = self.tavily.extract(urls=[url])
            pages = result.get("results", [])
            if pages:
                content = pages[0].get("raw_content", "")
                return content[:3000]  # Cap per page to stay within token budget
        except Exception as e:
            return f"[fetch failed: {e}]"
        return ""

    def run(self, topic: str) -> str:
        print(f"  [{self.name}] Planning search strategy for: '{topic}'")

        # Phase 1 — LLM plans the search strategy dynamically
        plan = self._plan_search(topic)
        print(f"  [{self.name}] Strategy: {plan.get('reasoning', 'n/a')}")
        print(f"  [{self.name}] Queries: {plan.get('queries', [])}")
        print(f"  [{self.name}] Target domains: {plan.get('authoritative_domains', [])}")

        queries = plan.get("queries", [topic])[:3]  # Max 3 queries
        domains = plan.get("authoritative_domains", [])

        # Phase 2 — Execute searches, boosting authoritative domains
        all_results = []
        seen_urls = set()

        for query in queries:
            search_kwargs = {
                "query": query,
                "search_depth": "advanced",
                "max_results": 5,
            }
            # Dynamically boost domains the LLM identified as authoritative
            if domains:
                search_kwargs["include_domains"] = domains[:5]

            try:
                response = self.tavily.search(**search_kwargs)
                for r in response.get("results", []):
                    url = r.get("url", "")
                    if url not in seen_urls:
                        seen_urls.add(url)
                        all_results.append(r)
            except Exception as e:
                print(f"  [{self.name}] ⚠ Search failed for '{query}': {e}")

        # Phase 3 — Directly fetch full content from top authoritative URLs
        top_urls = [r.get("url", "") for r in all_results[:3] if r.get("url")]
        fetched_pages = {}
        for url in top_urls:
            print(f"  [{self.name}] Fetching full content: {url}")
            fetched_pages[url] = self._fetch_url(url)

        # Format everything into a rich, structured payload for the Researcher
        formatted = f"=== SEARCH RESULTS FOR: {topic} ===\n"
        formatted += f"Strategy: {plan.get('reasoning', '')}\n\n"

        formatted += "--- Search Result Snippets ---\n"
        for i, r in enumerate(all_results, 1):
            url = r.get("url", "")
            formatted += f"\n[{i}] {r.get('title', 'No title')}\n"
            formatted += f"URL: {url}\n"
            formatted += f"Snippet: {r.get('content', '')[:500]}\n"

        formatted += "\n--- Full Page Content (Top Sources) ---\n"
        for url, content in fetched_pages.items():
            if content and not content.startswith("[fetch failed"):
                formatted += f"\nURL: {url}\n"
                formatted += f"Content:\n{content}\n"
                formatted += "-" * 40 + "\n"

        total = len(all_results)
        self.bus.publish(self.name, "search_results", formatted)
        print(f"  [{self.name}] ✓ Found {total} results, fetched {len(fetched_pages)} full pages.")
        return formatted