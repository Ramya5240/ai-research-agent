# 🔬 AI Research Agent

A fully autonomous research agent powered by **Claude claude-sonnet-4-20250514** that searches the web, reads webpages, and synthesizes structured research reports — all without any external agent frameworks.

> Built with native Anthropic `tool_use` API to demonstrate real understanding of how AI agents work under the hood.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![Anthropic](https://img.shields.io/badge/Powered%20by-Claude%203.5-orange?logo=anthropic)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red?logo=streamlit)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Demo

The agent runs a **ReAct loop** (Reason → Act → Observe → Repeat):

```
User: "What are the best AI agent frameworks in 2025?"

Agent → [web_search: "AI agent frameworks 2025"]
      → [read_webpage: "https://..."]
      → [web_search: "LangGraph vs CrewAI comparison"]
      → [read_webpage: "https://..."]
      → Synthesizes structured report with sources
```

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    User Query                        │
└───────────────────────┬─────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────┐
│              Claude claude-sonnet-4-20250514 (Reasoning)       │
│                                                      │
│  1. Understands the question                         │
│  2. Decides which tool to call                       │
│  3. Reads tool results                               │
│  4. Repeats until it has enough information          │
│  5. Writes final structured report                   │
└────────────┬──────────────────────┬─────────────────┘
             │                      │
             ▼                      ▼
┌────────────────────┐   ┌──────────────────────────┐
│    web_search      │   │      read_webpage         │
│                    │   │                           │
│  DuckDuckGo API    │   │  requests + BeautifulSoup │
│  No key required   │   │  Cleans & extracts text   │
└────────────────────┘   └──────────────────────────┘
```

**Key design decision:** This agent uses the raw Anthropic SDK with no LangChain or LlamaIndex. This keeps the code transparent and easy to debug — you can see exactly what Claude is doing at every step.

---

## Features

- 🔍 **Web search** — DuckDuckGo (no API key required)
- 📄 **Webpage reading** — extracts clean text, ignores ads/nav
- 🔄 **ReAct loop** — multi-step reasoning and tool use
- 📊 **Live agent trace** — see every search and page read in real time
- 📋 **Structured reports** — summary, key findings, details, sources
- ⚡ **CLI + Web UI** — use from terminal or Streamlit interface

---

## Quickstart

### 1. Clone & install

```bash
git clone https://github.com/yourusername/ai-research-agent.git
cd ai-research-agent

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

Or export it directly:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. Run

**Streamlit web UI:**
```bash
streamlit run app.py
```

**Command line:**
```bash
python cli.py "What is MCP (Model Context Protocol)?"

# With verbose agent reasoning:
python cli.py --verbose "Compare RAG vs fine-tuning for production LLMs"
```

---

## Project Structure

```
ai-research-agent/
├── agent/
│   ├── __init__.py       # Public API
│   ├── agent.py          # ReAct loop — core agent logic
│   ├── tools.py          # Tool implementations + schemas
│   └── prompts.py        # System prompt
├── app.py                # Streamlit web UI
├── cli.py                # Command-line interface
├── requirements.txt
├── .env.example
└── README.md
```

---

## How It Works (Code Walkthrough)

### Tool definitions
Tools are defined as JSON schemas that Claude understands:

```python
# agent/tools.py
TOOL_DEFINITIONS = [
    {
        "name": "web_search",
        "description": "Search the web for current information...",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer", "default": 5}
            },
            "required": ["query"]
        }
    },
    # ... read_webpage tool
]
```

### ReAct loop
```python
# agent/agent.py (simplified)
while True:
    response = claude.messages.create(tools=TOOL_DEFINITIONS, messages=messages)

    if response.stop_reason == "end_turn":
        return response  # Claude finished — we have our answer

    # Claude wants to call a tool
    for block in response.content:
        if block.type == "tool_use":
            result = TOOL_MAP[block.name](**block.input)
            tool_results.append(result)

    # Feed results back to Claude
    messages.append({"role": "assistant", "content": response.content})
    messages.append({"role": "user", "content": tool_results})
```

---

## Extending the Agent

Adding a new tool takes 2 steps:

**1. Implement the function:**
```python
# agent/tools.py
def calculate(expression: str) -> float:
    """Safely evaluate a math expression."""
    return eval(expression, {"__builtins__": {}})
```

**2. Add the schema:**
```python
TOOL_DEFINITIONS.append({
    "name": "calculate",
    "description": "Evaluate a math expression",
    "input_schema": {
        "type": "object",
        "properties": {
            "expression": {"type": "string"}
        },
        "required": ["expression"]
    }
})

TOOL_MAP["calculate"] = calculate
```

That's it. Claude will automatically start using the new tool when appropriate.

---

## Roadmap

- [ ] Add OpenAI GPT-4o as alternative backend
- [ ] Persistent conversation history
- [ ] Export reports as PDF/Markdown
- [ ] Add a `code_execute` tool for data analysis tasks
- [ ] Streaming token output for faster perceived response

---

## License

MIT — use freely, attribution appreciated.

---

*Built as part of my AI Engineering learning journey. See also: [coming soon — RAG Pipeline, Multi-Agent Crew]*
