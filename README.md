# Multi-Agent Research Pipeline

Four AI agents collaborate to research any topic and produce a cited, sourced report.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

## Stack

| | Tool | Cost |
|---|---|---|
| LLM | Groq (`moonshotai/kimi-k2-instruct-0905`) | Free |
| Search | Tavily | Free |
| Language | Python 3.9+ | Free |

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/multi-agent-system.git
cd multi-agent-system
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env`:
```
GROQ_API_KEY=your-key     # console.groq.com
TAVILY_API_KEY=your-key   # tavily.com
```

```bash
python orchestrator.py
```

## Architecture

```
Orchestrator
├── SearcherAgent    → fetches live web data
├── ResearcherAgent  → structures results with citations
├── AnalystAgent     → identifies gaps and implications  
└── WriterAgent      → produces the final report

All agents communicate through a shared MessageBus (pub/sub).
```

## Project Structure

```
├── orchestrator.py
├── message_bus.py
├── agents/
│   ├── base_agent.py
│   ├── searcher.py
│   ├── researcher.py
│   ├── analyst.py
│   └── writer.py
├── .env
└── requirements.txt
```

## License

MIT