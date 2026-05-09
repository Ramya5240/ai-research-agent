"""
Tools available to the research agent.
Each tool is a plain Python function — the agent decides when and how to call them.
"""

from typing import List, Dict

import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def web_search(query: str, max_results: int = 5) -> List[Dict]:
    """
    Search the web using DuckDuckGo (no API key required).
    Returns a list of results with title, url, and snippet.
    """
    try:
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
            }
            for r in raw
        ]
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]


def read_webpage(url: str, max_chars: int = 4000) -> str:
    """
    Fetch and extract readable text from a webpage.
    Strips nav, footer, scripts, and ads — returns clean article text.
    """
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=12)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header",
                          "aside", "advertisement", "iframe"]):
            tag.decompose()

        # Prefer <article> or <main> if present
        main = soup.find("article") or soup.find("main") or soup.body
        if not main:
            return "Could not extract content from this page."

        lines = [line.strip() for line in main.get_text(separator="\n").splitlines() if line.strip()]
        text = "\n".join(lines)
        return text[:max_chars] + ("..." if len(text) > max_chars else "")

    except requests.exceptions.Timeout:
        return "Error: Page took too long to load."
    except requests.exceptions.HTTPError as e:
        return f"Error: HTTP {e.response.status_code} for {url}"
    except Exception as e:
        return f"Error reading page: {str(e)}"


# Tool schemas for the Anthropic API
TOOL_DEFINITIONS = [
    {
        "name": "web_search",
        "description": (
            "Search the web for current information on any topic. "
            "Use this first to find relevant sources before reading them. "
            "Returns titles, URLs, and snippets."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A specific, well-formed search query",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Number of results to return (default: 5, max: 10)",
                    "default": 5,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "read_webpage",
        "description": (
            "Fetch and read the full content of a webpage. "
            "Use this after web_search to get deeper information from a specific URL. "
            "Returns the cleaned article text."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The full URL to read (must start with http:// or https://)",
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Max characters to return (default: 4000)",
                    "default": 4000,
                },
            },
            "required": ["url"],
        },
    },
]

TOOL_MAP = {
    "web_search": web_search,
    "read_webpage": read_webpage,
}
