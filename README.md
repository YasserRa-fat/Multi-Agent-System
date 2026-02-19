# Multi-Agent Research Pipeline

A multi-agent AI system where four specialized agents collaborate to research any topic and produce a grounded, fully-cited report. Built with a custom lightweight orchestrator — no LangChain, no AutoGen.

The core design principle: **real web data is fetched before any LLM touches the topic**, so agents can only summarize what was actually found. Missing information is surfaced honestly rather than filled with guesses.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq-orange)
![Tavily](https://img.shields.io/badge/Search-Tavily-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## How It Works

```
Orchestrator
├── [1] SearcherAgent    → asks the LLM to plan the best search strategy for the topic,
│                          executes targeted queries via Tavily, fetches full page content
│                          from the most authoritative sources found
│
├── [2] ResearcherAgent  → structures the raw search results into organized research.
│                          every factual claim must cite a source URL or be marked
│                          "NOT FOUND IN SOURCES"
│
├── [3] AnalystAgent     → evaluates source reliability, flags conflicting data,
│                          identifies gaps, and adds strategic implications
│                          (clearly labelled as inference)
│
└── [4] WriterAgent      → synthesizes research + analysis into a polished final report.
                           honest about limitations, never invents to fill gaps.
```

Agents communicate through a shared **MessageBus** using a pub/sub pattern — they never reference each other directly, only named channels. This keeps the system loosely coupled and easy to extend.

The final report is printed to the terminal and saved as `report.md`.

---

## Tech Stack

| Component | Tool | Details |
|---|---|---|
| LLM | [Groq](https://console.groq.com) | `moonshotai/kimi-k2-instruct-0905` — strong instruction-following, free |
| Web Search | [Tavily](https://tavily.com) | Built for LLM agents, returns clean structured results, free tier |
| Language | Python 3.9+ | No external AI frameworks |

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/multi-agent-system.git
cd multi-agent-system

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac / Linux

pip install -r requirements.txt
```

### 2. Get your API keys

Both are free — no credit card required.

| Key | Where to get it |
|---|---|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) → Sign in → API Keys → Create Key |
| `TAVILY_API_KEY` | [tavily.com](https://tavily.com) → Sign up → Dashboard → Copy API Key |

### 3. Create a `.env` file in the project root

```env
GROQ_API_KEY=your-groq-key-here
TAVILY_API_KEY=your-tavily-key-here
```

### 4. Run

```bash
python orchestrator.py
```

Enter any research topic when prompted. The report is saved to `report.md`.

---

## Project Structure

```
├── orchestrator.py       # Entry point — controls pipeline and agent execution order
├── message_bus.py        # In-memory pub/sub layer agents use to pass data
│
├── agents/
│   ├── base_agent.py     # Abstract base class — shared LLM call, shared interface
│   ├── searcher.py       # LLM-planned search strategy + Tavily execution + page fetch
│   ├── researcher.py     # Structures search results into strictly cited research
│   ├── analyst.py        # Source evaluation, gap detection, critical analysis
│   └── writer.py         # Final report — cited facts, labelled inferences, honest gaps
│
├── .env                  # Your API keys — never committed to git
├── .gitignore
└── requirements.txt
```

---

## Adding a New Agent

The system is designed to be extended. Adding an agent requires one new file and two lines in `orchestrator.py` — nothing else changes.

```python
# agents/my_agent.py
from agents.base_agent import BaseAgent

class MyAgent(BaseAgent):
    def __init__(self, client, bus):
        super().__init__("MyAgent", "Does one specific job", client, bus)

    def run(self, topic: str) -> str:
        data = self.bus.read_latest("some_channel")
        output = self._call_llm(SYSTEM_PROMPT, user_prompt)
        self.bus.publish(self.name, "my_channel", output)
        return output
```

---

## License

MIT