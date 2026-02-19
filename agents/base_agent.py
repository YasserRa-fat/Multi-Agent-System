"""
agents/base_agent.py
--------------------
Abstract base class for all agents.

Model: moonshotai/kimi-k2-instruct-0905
  - Currently available on Groq (preview tier, free)
  - Excellent instruction-following = much less hallucination
  - Strong at staying within provided context without inventing facts
  - Get your free key at: https://console.groq.com

Fallback if Kimi K2 is ever deprecated:
  - llama-3.3-70b-versatile  (production-stable, always available)
  - openai/gpt-oss-120b      (120B reasoning model, also on Groq)
"""

from abc import ABC, abstractmethod
from groq import Groq
from message_bus import MessageBus


class BaseAgent(ABC):
    def __init__(
        self,
        name: str,
        role: str,
        client: Groq,
        bus: MessageBus,
        model: str = "moonshotai/kimi-k2-instruct-0905",
    ):
        self.name = name
        self.role = role
        self.client = client
        self.bus = bus
        self.model = model

    def _call_llm(self, system: str, user: str, max_tokens: int = 2000) -> str:
        """Wrapper around the Groq chat completions API."""
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content or ""

    @abstractmethod
    def run(self, topic: str) -> str:
        """Execute the agent's task and return its output."""
        ...