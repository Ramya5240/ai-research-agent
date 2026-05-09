from typing import List, Dict
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def web_search(query: str, max_results: int = 5) -> List[Dict]:
    try:
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
        return [{"title": r.get("title",""), "url": r.get("href",""), "snippet": r.get("body","")} for r in raw]
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]


def read_webpage(url: str, max_chars: int = 4000) -> str:
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=12)
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script","style","nav","footer","header","aside"]):
            tag.decompose()
        main = soup.find("article") or soup.find("main") or soup.body
        if not main:
            return "Could not extract content."
        lines = [l.strip() for l in main.get_text(separator="\n").splitlines() if l.strip()]
        text = "\n".join(lines)
        return text[:max_chars]
    except Exception as e:
        return f"Error: {str(e)}"


TOOL_DEFINITIONS = [
    {
        "name": "web_search",
        "description": "Search the web for current information. Returns titles, URLs, and snippets.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "default": 5}
            },
            "required": ["query"]
        }
    },
    {
        "name": "read_webpage",
        "description": "Fetch and read the content of a webpage URL.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "max_chars": {"type": "integer", "default": 4000}
            },
            "required": ["url"]
        }
    }
]

TOOL_MAP = {"web_search": web_search, "read_webpage": read_webpage}
