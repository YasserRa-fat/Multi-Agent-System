"""
orchestrator.py
---------------
Lightweight custom multi-agent orchestrator.

Pipeline (in order):
  1. SearcherAgent   → fetches REAL web data via Tavily
  2. ResearcherAgent → structures the raw search results into research
  3. AnalystAgent    → adds critical analysis and identifies gaps
  4. WriterAgent     → produces a polished final report

Agents communicate via a shared MessageBus (in-memory pub/sub).
No external frameworks — just Groq (free LLM) + Tavily (free search).

Setup:
  GROQ_API_KEY  → https://console.groq.com  (free)
  TAVILY_API_KEY → https://tavily.com        (free)
"""

import os
from dotenv import load_dotenv
from groq import Groq
from agents.searcher import SearcherAgent
from agents.researcher import ResearcherAgent
from agents.analyst import AnalystAgent
from agents.writer import WriterAgent
from message_bus import MessageBus

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


class Orchestrator:
    """
    Controls agent execution order and routes messages between agents.
    Acts as the 'manager' in a manager-worker pattern.

    Agent communication is decoupled via MessageBus — agents never
    reference each other directly, only the shared message channels.
    """

    def __init__(self):
        self.bus = MessageBus()
        self.agents = {
            "searcher":   SearcherAgent(client, self.bus),
            "researcher": ResearcherAgent(client, self.bus),
            "analyst":    AnalystAgent(client, self.bus),
            "writer":     WriterAgent(client, self.bus),
        }

    def run(self, topic: str) -> str:
        print(f"\n{'='*60}")
        print(f"  MULTI-AGENT PIPELINE STARTING")
        print(f"  Topic: {topic}")
        print(f"{'='*60}\n")

        # Step 1 — Search the real web (prevents hallucination)
        print("[Orchestrator] → Dispatching to SearcherAgent...")
        self.agents["searcher"].run(topic)

        # Step 2 — Structure the raw search results into research
        print("\n[Orchestrator] → Dispatching to ResearcherAgent...")
        self.agents["researcher"].run(topic)

        # Step 3 — Critically analyse the research
        print("\n[Orchestrator] → Dispatching to AnalystAgent...")
        self.agents["analyst"].run(topic)

        # Step 4 — Write the final polished report
        print("\n[Orchestrator] → Dispatching to WriterAgent...")
        final_report = self.agents["writer"].run(topic)

        print(f"\n{'='*60}")
        print("  PIPELINE COMPLETE")
        print(f"{'='*60}\n")
        return final_report


if __name__ == "__main__":
    topic = input("Enter a research topic (or press Enter for default): ").strip()
    if not topic:
        topic = "The impact of large language models on software engineering"

    orchestrator = Orchestrator()
    report = orchestrator.run(topic)

    print("\n" + "="*60)
    print("FINAL REPORT")
    print("="*60)
    print(report)

    with open("report.md", "w", encoding="utf-8") as f:
        f.write(f"# Report: {topic}\n\n")
        f.write(report)
    print("\n[Orchestrator] Report saved to report.md")