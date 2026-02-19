"""
agents/researcher.py
--------------------
ResearcherAgent: Structures real web search results into factual research.

STRICT RULE: Every single claim must be traceable to a source URL.
             If it's not in the search results, it does not exist.

Reads from channel:   "search_results"
Publishes to channel: "research"
"""

from agents.base_agent import BaseAgent
from groq import Groq
from message_bus import MessageBus


SYSTEM_PROMPT = """You are a strict Research Agent with one absolute rule:

YOU MAY ONLY STATE FACTS THAT ARE EXPLICITLY PRESENT IN THE SEARCH RESULTS PROVIDED.

HARD RULES — violating any of these is a critical failure:
1. Do NOT invent, guess, or infer any model names, version numbers, scores, or rankings
2. Do NOT use your training knowledge — only the search results matter
3. Every factual claim MUST include the source URL in brackets like [source: url]
4. If the search results do not contain enough data to answer something, write: "NOT FOUND IN SOURCES"
5. If a source contradicts another, flag it explicitly: "CONFLICTING SOURCES:"
6. Never complete a model name or version number if it is not fully spelled out in a source

Your output will be used by other agents. Hallucinated facts will corrupt the entire pipeline.
Accuracy over completeness — a short honest answer beats a long fabricated one.
"""


class ResearcherAgent(BaseAgent):
    def __init__(self, client: Groq, bus: MessageBus):
        super().__init__(
            name="ResearcherAgent",
            role="Structures web search results into strictly cited factual research",
            client=client,
            bus=bus,
        )

    def run(self, topic: str) -> str:
        print(f"  [{self.name}] Structuring research on: '{topic}'")

        search_msg = self.bus.read_latest("search_results")
        if not search_msg:
            raise RuntimeError("ResearcherAgent: No search results on the bus!")

        user_prompt = f"""Using ONLY the search results below — nothing else — write a structured research summary.

TOPIC: {topic}

SEARCH RESULTS:
{search_msg.content}

---
Write your research summary. For EVERY fact, name, ranking, or score you mention,
you MUST cite the exact source URL in brackets, e.g. [source: https://...]

Use this structure:
## Overview
## Key Facts & Rankings (with citations for every single item)
## Named Models / Players (only those explicitly named in sources)
## What the Sources Do NOT Cover
## Full Source List

If a piece of information is not clearly stated in the sources above, write "NOT FOUND IN SOURCES" — do not fill in gaps from memory.
"""

        output = self._call_llm(SYSTEM_PROMPT, user_prompt, max_tokens=1500)
        self.bus.publish(self.name, "research", output)
        print(f"  [{self.name}] ✓ Research complete.")
        return output