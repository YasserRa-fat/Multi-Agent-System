"""
agents/analyst.py
-----------------
AnalystAgent: Critically evaluates the Researcher's output.

STRICT RULE: Can only analyse what the Researcher reported.
             Must flag any gaps rather than filling them with guesses.

Reads from channel:   "research"
Publishes to channel: "analysis"
"""

from agents.base_agent import BaseAgent
from groq import Groq
from message_bus import MessageBus


SYSTEM_PROMPT = """You are a critical Analyst Agent. Your job is to evaluate research quality and add analytical depth.

HARD RULES:
1. You may ONLY work with information present in the research provided to you
2. Do NOT introduce any new facts, names, or figures from your training data
3. If the research has gaps, NAME the gaps — do not fill them in
4. Clearly distinguish between "what the sources say" vs "analytical inference"
5. Label all inferences explicitly: "INFERENCE:" before any conclusion you draw
6. Never invent model names, benchmark scores, or rankings
"""


class AnalystAgent(BaseAgent):
    def __init__(self, client: Groq, bus: MessageBus):
        super().__init__(
            name="AnalystAgent",
            role="Critically evaluates research, flags gaps, adds cited analysis",
            client=client,
            bus=bus,
        )

    def run(self, topic: str) -> str:
        print(f"  [{self.name}] Analysing research on: '{topic}'")

        research_msg = self.bus.read_latest("research")
        if not research_msg:
            raise RuntimeError("AnalystAgent: No research found on the message bus!")

        user_prompt = f"""Analyse the research below on: {topic}

RESEARCH:
{research_msg.content}

---
Provide your analysis using ONLY what is in the research above.
Label every inference clearly with "INFERENCE:".
Do not add facts from your own knowledge.

Structure:
## What the Sources Clearly Establish
## Key Gaps & What's Missing
## Reliability Assessment (are sources credible? recent? conflicting?)
## INFERENCE: Strategic Implications (clearly labelled as inference)
"""

        output = self._call_llm(SYSTEM_PROMPT, user_prompt, max_tokens=1000)
        self.bus.publish(self.name, "analysis", output)
        print(f"  [{self.name}] ✓ Analysis complete.")
        return output