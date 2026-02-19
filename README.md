# Multi-Agent Research Pipeline

A production-quality multi-agent system built from scratch using **pure Python**,
**Groq** (free LLM API), and **Tavily** (free web search API).

No LangChain. No AutoGen. No magic frameworks. Just clean architecture you can
read, understand, and explain in an interview.

---

## Table of Contents

1. [What It Does](#what-it-does)
2. [Quick Start](#quick-start)
3. [Project Structure](#project-structure)
4. [Architecture Deep Dive](#architecture-deep-dive)
5. [File-by-File Explanation](#file-by-file-explanation)
6. [How Data Flows Through the System](#how-data-flows-through-the-system)
7. [Design Decisions & Why They Matter](#design-decisions--why-they-matter)
8. [How Hallucination Is Prevented](#how-hallucination-is-prevented)
9. [How to Extend the System](#how-to-extend-the-system)
10. [Troubleshooting](#troubleshooting)

---

## What It Does

You type a research topic. Four AI agents collaborate to produce a cited,
grounded, honest report — fetching real web data, structuring it, analysing it,
and writing the final output.

Example:
```
Topic: "What are the top 3 coding LLMs on OpenRouter?"

Agent 1 (Searcher)   → hits openrouter.ai directly, fetches real rankings
Agent 2 (Researcher) → structures the data, cites every claim with a URL
Agent 3 (Analyst)    → identifies gaps, flags conflicting sources
Agent 4 (Writer)     → writes a polished report, marks inferences clearly
```

The report cites real URLs, admits when data is missing, and never invents
model names or scores.

---

## Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/multi-agent-system.git
cd multi-agent-system
```

### 2. Create and activate a virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Get your free API keys

**Groq** (the LLM — think of it as the "brain"):
- Go to https://console.groq.com
- Sign in with Google
- Click "API Keys" → "Create API Key"
- Copy the key

**Tavily** (the web search — gives agents real-time internet access):
- Go to https://tavily.com
- Sign up (free tier is generous)
- Copy your API key from the dashboard

### 5. Create a `.env` file in the project root
```
GROQ_API_KEY=your-groq-key-here
TAVILY_API_KEY=your-tavily-key-here
```

### 6. Run it
```bash
python orchestrator.py
```

Type your research topic when prompted and press Enter.
The final report is printed to the terminal and saved as `report.md`.

---

## Project Structure

```
multi-agent-system/
│
├── orchestrator.py        ← ENTRY POINT. Controls the pipeline.
├── message_bus.py         ← Shared communication layer between agents.
│
├── agents/
│   ├── __init__.py        ← Makes agents/ a Python package (empty file).
│   ├── base_agent.py      ← Abstract parent class all agents inherit from.
│   ├── searcher.py        ← Agent 1: fetches real web data via Tavily.
│   ├── researcher.py      ← Agent 2: structures search results into research.
│   ├── analyst.py         ← Agent 3: adds critical analysis, flags gaps.
│   └── writer.py          ← Agent 4: writes the final polished report.
│
├── .env                   ← Your API keys. NEVER commit this to GitHub.
├── .gitignore             ← Tells Git to ignore .env, venv/, __pycache__/, etc.
├── requirements.txt       ← Python dependencies (3 packages total).
└── README.md              ← This file.
```

---

## Architecture Deep Dive

### The Big Picture

```
                        ┌─────────────────────────────┐
                        │         Orchestrator         │
                        │  (pipeline controller /      │
                        │   manager-worker pattern)    │
                        └──┬──────┬──────┬──────┬──────┘
                           │      │      │      │
                    calls  │      │      │      │  in this order:
                           ▼      ▼      ▼      ▼
                        [1]    [2]    [3]    [4]
                      Search Research Analyst Writer
                        Agent  Agent   Agent  Agent
                           │      │      │      │
                           │      │      │      │
                           ▼      ▼      ▼      ▼
                        ┌─────────────────────────────┐
                        │         MessageBus           │
                        │  (in-memory pub/sub store)   │
                        │                             │
                        │  channels:                  │
                        │    "search_results"  ←──[1] │
                        │    "research"        ←──[2] │
                        │    "analysis"        ←──[3] │
                        │    "final_report"    ←──[4] │
                        └─────────────────────────────┘
```

### Two Core Patterns Used

**1. Manager-Worker Pattern**
The Orchestrator is the "manager". It decides which agent runs, in what order,
and when the pipeline is complete. Agents are the "workers" — they do one job
and report back. The manager never does the actual work itself.

**2. Publish-Subscribe (Pub/Sub) Pattern**
Agents don't talk to each other directly. Instead they "publish" their output
to a named channel on the MessageBus, and other agents "subscribe" (read) from
channels they need. This is the same pattern used in professional message
brokers like RabbitMQ or Kafka — just simplified to in-memory for this project.

Why does this matter? If Agent 2 (Researcher) called Agent 1 (Searcher) directly,
they'd be tightly coupled — changing Searcher would break Researcher. With the
bus, each agent only knows about the bus, not about each other. You can swap out
any agent without touching the others.

---

## File-by-File Explanation

---

### `orchestrator.py` — The Entry Point

**What it does:**
Controls the entire pipeline. Instantiates all agents, runs them in order,
and collects the final report.

**Key concepts:**

```python
load_dotenv()
```
Reads your `.env` file and loads `GROQ_API_KEY` and `TAVILY_API_KEY` into the
environment so all agents can access them via `os.environ.get(...)`.

```python
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
```
Creates ONE shared Groq client. This client is passed into every agent — they
all share it rather than each creating their own. This is the Dependency
Injection pattern: agents don't create their own dependencies, they receive them.

```python
self.agents = {
    "searcher":   SearcherAgent(client, self.bus),
    "researcher": ResearcherAgent(client, self.bus),
    "analyst":    AnalystAgent(client, self.bus),
    "writer":     WriterAgent(client, self.bus),
}
```
Each agent gets the same `client` (LLM access) and the same `bus` (shared
communication). This is how they all share state without knowing about each other.

```python
def run(self, topic: str) -> str:
    self.agents["searcher"].run(topic)
    self.agents["researcher"].run(topic)
    self.agents["analyst"].run(topic)
    return self.agents["writer"].run(topic)
```
The pipeline is sequential (one after another). Each agent's output sits on the
bus waiting for the next agent to read it. The orchestrator just triggers each
step — it doesn't process any data itself.

---

### `message_bus.py` — The Communication Layer

**What it does:**
A simple in-memory key-value store where agents post and read messages.
Think of it as a shared whiteboard — any agent can write to it or read from it.

**Key concepts:**

```python
@dataclass
class Message:
    sender: str
    channel: str
    content: Any
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
```
`@dataclass` is a Python decorator that auto-generates `__init__`, `__repr__`,
etc. so you don't have to write boilerplate. Every message knows WHO sent it,
WHICH channel it's on, WHAT the content is, and WHEN it was sent.

```python
self._channels: dict[str, list[Message]] = {}
```
The bus stores messages as a dictionary: channel name → list of messages.
Multiple messages can exist on the same channel (full history is kept).

```python
def publish(self, sender, channel, content):
    msg = Message(sender=sender, channel=channel, content=content)
    self._channels[channel].append(msg)
```
Agents call this to post their output. Channel is created automatically if it
doesn't exist yet.

```python
def read_latest(self, channel):
    messages = self._channels.get(channel, [])
    return messages[-1] if messages else None
```
Returns the most recent message on a channel. `[-1]` is Python for "last item
in a list". Returns `None` if no messages exist yet (not an error — agents
check for this and raise a clear error if they're called out of order).

---

### `agents/base_agent.py` — The Abstract Parent Class

**What it does:**
Defines the shared interface and shared behaviour that ALL agents inherit.
No agent is instantiated directly from this class — it's a blueprint only.

**Key concepts:**

```python
from abc import ABC, abstractmethod
```
`ABC` = Abstract Base Class. A class that cannot be instantiated directly.
`abstractmethod` = a method that MUST be implemented by every subclass.
If a subclass forgets to implement `run()`, Python raises an error immediately.

```python
class BaseAgent(ABC):
    def __init__(self, name, role, client, bus, model="moonshotai/kimi-k2-instruct-0905"):
```
Every agent gets: a name (for logging), a role (for documentation), the shared
Groq client, the shared message bus, and a default model. Any agent can override
the model if needed by passing a different one.

**Why `moonshotai/kimi-k2-instruct-0905`?**
Kimi K2 is a large instruction-following model available free on Groq. It is
significantly better at following strict rules in system prompts (like "never
invent facts") compared to general-purpose models. This directly reduces
hallucination. The model string must match exactly what Groq's API accepts —
check https://console.groq.com/docs/models if you get a model error.

```python
def _call_llm(self, system: str, user: str, max_tokens: int = 2000) -> str:
    response = self.client.chat.completions.create(
        model=self.model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.choices[0].message.content or ""
```
This is the one place in the entire codebase where the LLM is actually called.
All agents use this method — so if you wanted to switch from Groq to OpenAI,
you'd only change this one method. The `system` message sets the agent's
personality and hard rules. The `user` message is the actual task.
`max_tokens` caps the response length to control cost and speed.

```python
@abstractmethod
def run(self, topic: str) -> str:
    ...
```
Every agent MUST implement `run()`. The `...` is Python's way of saying "this
is intentionally empty — subclasses will fill it in". This enforces a consistent
interface: the Orchestrator can call `.run(topic)` on any agent without knowing
which specific agent it is.

---

### `agents/searcher.py` — Agent 1: The Web Searcher

**What it does:**
Fetches real, current data from the web before any LLM processing happens.
This is the anti-hallucination foundation of the whole system.

**Key concepts:**

**Phase 1 — Search Planning (LLM decides strategy)**
```python
def _plan_search(self, topic: str) -> dict:
    response = self._call_llm(PLANNER_SYSTEM, f"Plan search strategy: {topic}")
```
Instead of hardcoding queries or domains, the agent asks the LLM: "Given this
topic, what are the best search queries and which websites would have the real
answer?" The LLM returns structured JSON like:
```json
{
  "queries": ["openrouter rankings coding 2025", "openrouter.ai programming leaderboard"],
  "authoritative_domains": ["openrouter.ai"],
  "reasoning": "OpenRouter publishes live rankings on their own site"
}
```
This is dynamic — the strategy is different for every topic.

**JSON parsing with fallback:**
```python
try:
    return json.loads(cleaned)
except json.JSONDecodeError:
    return {"queries": [topic], "authoritative_domains": [], "reasoning": "fallback"}
```
LLMs sometimes fail to produce valid JSON despite instructions. The fallback
ensures the pipeline never crashes — it degrades gracefully to a basic search.

**Phase 2 — Targeted Search**
```python
if domains:
    search_kwargs["include_domains"] = domains[:5]
```
Tavily's `include_domains` parameter restricts results to only those websites.
If the LLM identified `openrouter.ai` as authoritative, results from reddit or
blogspam are excluded automatically. This is why the agent now finds the real
OpenRouter rankings instead of random third-party articles.

**Deduplication:**
```python
seen_urls = set()
if url not in seen_urls:
    seen_urls.add(url)
    all_results.append(r)
```
Multiple queries can return the same URL. A Python `set` is used for O(1)
lookup to efficiently deduplicate results across all queries.

**Phase 3 — Full Page Fetch**
```python
def _fetch_url(self, url: str) -> str:
    result = self.tavily.extract(urls=[url])
    content = result["results"][0]["raw_content"]
    return content[:3000]
```
Tavily's `extract()` method downloads and parses the actual page content (not
just a search snippet). This gives the Researcher 3000 characters of real page
text from the most authoritative sources, rather than a 500-character snippet.

---

### `agents/researcher.py` — Agent 2: The Fact Structurer

**What it does:**
Takes the raw dump of web search results and organises them into structured,
cited research. It cannot invent — it can only summarise and label what it finds.

**Key concepts:**

```python
search_msg = self.bus.read_latest("search_results")
if not search_msg:
    raise RuntimeError("ResearcherAgent: No search results on the bus!")
```
The agent reads from the bus and fails loudly if called out of order. This is
intentional — a silent failure (returning empty results) would be worse than
a crash with a clear error message.

**The System Prompt is the core of hallucination prevention:**
```
YOU MAY ONLY STATE FACTS THAT ARE EXPLICITLY PRESENT IN THE SEARCH RESULTS PROVIDED.

HARD RULES:
1. Do NOT invent, guess, or infer any model names, version numbers, scores
2. Do NOT use your training knowledge — only the search results matter
3. Every factual claim MUST include the source URL in brackets like [source: url]
4. If not found in sources, write: "NOT FOUND IN SOURCES"
```
The LLM is instructed to treat missing information as explicitly missing rather
than filling in gaps. The mandatory citation rule (`[source: url]`) means every
claim is traceable — if a URL doesn't exist, the fact shouldn't be in the report.

---

### `agents/analyst.py` — Agent 3: The Critical Thinker

**What it does:**
Reads the Researcher's structured output and adds analytical depth — identifying
what's reliable, what's missing, what conflicts, and what it means strategically.

**Key concepts:**

```python
research_msg = self.bus.read_latest("research")
```
The Analyst reads from the `"research"` channel, not `"search_results"`. It
never sees the raw web data — only the Researcher's structured output. This is
separation of concerns: each agent only handles the level of abstraction it's
responsible for.

**The inference labelling rule:**
```
HARD RULES:
4. Clearly distinguish between "what the sources say" vs "analytical inference"
5. Label all inferences explicitly: "INFERENCE:" before any conclusion
```
Any conclusion the Analyst draws from the data (rather than quoting the data
directly) must be labelled. This propagates into the final report — readers can
always tell whether something is a sourced fact or the AI's interpretation.

---

### `agents/writer.py` — Agent 4: The Report Author

**What it does:**
The final step. Reads both the research AND analysis channels, then synthesises
everything into a professional, readable report with a consistent structure.

**Key concepts:**

```python
research_msg = self.bus.read_latest("research")
analysis_msg = self.bus.read_latest("analysis")
```
The Writer is the only agent that reads from TWO channels. It combines the
factual layer (research) with the interpretive layer (analysis) to produce
a complete report that is both accurate and insightful.

**Honest gap reporting:**
```
## Gaps & Limitations of Available Data
(What we could NOT confirm from sources)
```
Instead of papering over missing data with vague language, the Writer is
instructed to surface gaps explicitly. A report that says "we could not confirm
the #3 model" is more useful — and more trustworthy — than one that invents it.

---

## How Data Flows Through the System

Here is exactly what gets written to and read from the bus at each step:

```
Step 1: SearcherAgent
  WRITES → channel "search_results"
  Content: Raw web data including snippets, URLs, and full page content
  ~4,000-8,000 characters

Step 2: ResearcherAgent
  READS  ← channel "search_results"
  WRITES → channel "research"
  Content: Structured markdown with citations for every claim
  ~2,000-4,000 characters

Step 3: AnalystAgent
  READS  ← channel "research"
  WRITES → channel "analysis"
  Content: Critical evaluation with gaps, reliability assessment, inferences
  ~1,000-2,000 characters

Step 4: WriterAgent
  READS  ← channel "research"
  READS  ← channel "analysis"
  WRITES → channel "final_report"
  Content: Final polished report in structured markdown
  ~1,500-3,000 characters
```

---

## Design Decisions & Why They Matter

### Why not use LangChain or AutoGen?

Frameworks hide complexity. This project intentionally avoids them so that:
1. You can read every line and understand exactly what's happening
2. There's no "magic" to debug when something goes wrong
3. You can explain the architecture in an interview without hand-waving
4. The codebase stays small (8 files, ~400 lines total)

### Why a MessageBus instead of direct agent calls?

Direct calls create tight coupling:
```python
# Tightly coupled — bad
class ResearcherAgent:
    def run(self):
        searcher = SearcherAgent()      # Researcher knows about Searcher
        results = searcher.get_results()
```

Pub/sub keeps agents decoupled:
```python
# Loosely coupled — good
class ResearcherAgent:
    def run(self):
        results = self.bus.read_latest("search_results")  # Just reads a channel
```

Adding or removing an agent requires zero changes to any other agent.

### Why does SearcherAgent use the LLM to plan searches?

Because the best search strategy depends entirely on the topic:
- For "OpenRouter rankings" → search `openrouter.ai` directly
- For "Python documentation" → search `docs.python.org`
- For "latest AI research" → search `arxiv.org`, `papers.nips.cc`

No hardcoded strategy could handle all cases. Letting the LLM reason about
which domains are authoritative for a given topic generalises to any subject.

### Why `Optional[Message]` instead of `Message | None`?

Python 3.10+ supports the `X | None` union syntax. Python 3.9 (which many
Windows users still have) does not. Using `Optional[X]` from the `typing`
module works on Python 3.9, 3.10, 3.11, and 3.12.

---

## How Hallucination Is Prevented

This was the core engineering challenge of the project. Three layers of defence:

**Layer 1 — Architecture (SearcherAgent runs first)**
The LLM never touches the topic until real web data has been fetched. The
Researcher only processes what was actually found on the web. If a model name
isn't in the search results, it cannot appear in the research.

**Layer 2 — Model Choice (Kimi K2)**
Kimi K2 is specifically strong at instruction-following — staying within
constraints rather than completing patterns from training data. Weaker models
(like Llama 3.3 70B) will "helpfully" fill in gaps with plausible-sounding
but invented facts. Kimi K2 is more likely to write "NOT FOUND IN SOURCES"
instead.

**Layer 3 — Prompt Engineering (Hard Rules)**
Every agent's system prompt uses explicit "HARD RULES" with consequences:
"Hallucinated facts will corrupt the entire pipeline." Framing violations as
systemic failures (not just mistakes) significantly reduces them.

The combination of all three layers is what produced the accurate OpenRouter
report — finding real rankings from `openrouter.ai` directly, citing them with
real URLs, and honestly flagging that two different leaderboards contradicted each other.

---

## How to Extend the System

### Adding a new agent

1. Create `agents/my_agent.py` inheriting from `BaseAgent`
2. Implement `run(self, topic: str) -> str`
3. Read from whatever channel(s) you need
4. Publish your output to a new channel
5. Register it in `orchestrator.py` and add one line to the pipeline

Example — a FactCheckerAgent:
```python
# agents/fact_checker.py
from agents.base_agent import BaseAgent

class FactCheckerAgent(BaseAgent):
    def __init__(self, client, bus):
        super().__init__("FactCheckerAgent", "Verifies claims against sources", client, bus)

    def run(self, topic: str) -> str:
        research = self.bus.read_latest("research")
        # ... call LLM to verify claims ...
        self.bus.publish(self.name, "fact_check", output)
        return output
```

Then in `orchestrator.py`:
```python
self.agents["fact_checker"] = FactCheckerAgent(client, self.bus)
# Add one line in run():
self.agents["fact_checker"].run(topic)
```

Zero changes to any existing agent.

### Switching the LLM provider

Change only `_call_llm()` in `base_agent.py`. Everything else stays the same.

### Making agents run in parallel

Right now agents run sequentially. If you wanted agents 2 and 3 to run at the
same time (after agent 1), you'd use Python's `threading` or `asyncio`:
```python
import threading
t1 = threading.Thread(target=self.agents["researcher"].run, args=(topic,))
t2 = threading.Thread(target=self.agents["analyst"].run, args=(topic,))
```
The MessageBus would need a thread lock (`threading.Lock`) added to `publish()`.

---

## Troubleshooting

**`model_decommissioned` error**
Groq periodically retires models. Update the `model` parameter in
`base_agent.py` to a current model. Check https://console.groq.com/docs/models
for the current list.

**`BadRequestError: credit balance too low`**
This is the Anthropic API, not Groq. Make sure your `.env` has `GROQ_API_KEY`,
not `ANTHROPIC_API_KEY`, and that `load_dotenv()` is at the top of orchestrator.py.

**`JSON parse failed` warning from SearcherAgent**
The LLM returned non-JSON despite instructions. The agent falls back to a basic
search automatically — not a crash, just slightly less optimal targeting.
Happens occasionally with all models; the fallback handles it gracefully.

**Report is vague or says "NOT FOUND IN SOURCES" for everything**
Tavily didn't find good sources. Try a more specific topic, or check that your
`TAVILY_API_KEY` is set correctly. You can debug by printing `search_msg.content`
in `researcher.py` to see what the Searcher actually found.

**`TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'`**
You're on Python 3.9. This was fixed in `message_bus.py` — make sure you have
the latest version of that file which uses `Optional[Message]` not `Message | None`.

---

## Tech Stack

| Component | Tool | Cost |
|---|---|---|
| LLM | Groq / Kimi K2 Instruct | Free |
| Web Search | Tavily | Free tier |
| Orchestration | Custom Python | Free |
| Language | Python 3.9+ | Free |
| Dependencies | groq, tavily-python, python-dotenv | Free |

---

## License

MIT — use it, modify it, learn from it.