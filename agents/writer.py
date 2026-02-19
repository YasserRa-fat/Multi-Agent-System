"""
agents/writer.py
----------------
WriterAgent: Synthesizes research + analysis into a polished final report.

STRICT RULE: Only writes what was established by the Researcher and Analyst.
             Clearly marks inferences. Never invents to fill gaps.

Reads from channels: "research", "analysis"
Publishes to channel: "final_report"
"""

from agents.base_agent import BaseAgent
from groq import Groq
from message_bus import MessageBus


SYSTEM_PROMPT = """You are a professional Writer Agent producing a final report.

HARD RULES — these are non-negotiable:
1. Only include facts that appear in the Research or Analysis provided to you
2. Do NOT use your own training knowledge to fill gaps or complete information
3. If sources were incomplete, say so honestly in the report — do not hide it
4. Every specific claim (model name, score, ranking, statistic) must have a source citation
5. Mark all inferences clearly with "(inferred)" in the text
6. A report that honestly says "sources were limited" is BETTER than one that invents details
7. Never invent or complete model names, version numbers, or benchmark scores

Your report will be read by people making real decisions. Accuracy is everything.
"""


class WriterAgent(BaseAgent):
    def __init__(self, client: Groq, bus: MessageBus):
        super().__init__(
            name="WriterAgent",
            role="Writes honest, fully-cited final reports from verified research only",
            client=client,
            bus=bus,
        )

    def run(self, topic: str) -> str:
        print(f"  [{self.name}] Writing final report on: '{topic}'")

        research_msg = self.bus.read_latest("research")
        analysis_msg = self.bus.read_latest("analysis")

        if not research_msg or not analysis_msg:
            raise RuntimeError("WriterAgent: Missing research or analysis on the bus!")

        user_prompt = f"""Write a final report on: {topic}

Use ONLY the research and analysis below. Cite sources for every specific claim.
Mark all inferences with "(inferred)". Be honest about gaps — do not invent.

RESEARCH:
{research_msg.content}

ANALYSIS:
{analysis_msg.content}

---
Write the report in this structure:

# {topic}

## Executive Summary
(What the sources actually confirmed — be honest if data was limited)

## What the Sources Established
(Only verified, cited facts)

## Gaps & Limitations of Available Data
(What we could NOT confirm from sources)

## Implications
(Clearly mark as "(inferred)" anything that is your interpretation)

## Sources
(List all URLs referenced)
"""

        output = self._call_llm(SYSTEM_PROMPT, user_prompt, max_tokens=1500)
        self.bus.publish(self.name, "final_report", output)
        print(f"  [{self.name}] ✓ Report written.")
        return output