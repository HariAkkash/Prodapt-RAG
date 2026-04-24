"""
Tool: web_search
Purpose: Live web search using DuckDuckGo for recent news, awards, director updates.
Run standalone: python tools/web_search.py "Oppenheimer awards 2024"
"""

import json
import sys
from duckduckgo_search import DDGS


def web_search(query: str, max_results: int = 3) -> dict:
    """
    Use this tool to find recent or live information about films, directors,
    awards ceremonies, box office news, or anything that may have happened
    after 2023. Use this for questions about 'recent', 'latest', 'current',
    'news', 'today', or any event that requires up-to-date information.
    Do NOT use this for questions answerable from the review documents or
    the box office CSV — only use it when recency is required.

    Input: a short search query string (under 10 words)
    Output: dict with 'query' and 'results' list of {title, snippet, url}
    """
    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "snippet": r.get("body", ""),
                    "url": r.get("href", ""),
                })
    except Exception as e:
        return {"query": query, "results": [], "error": str(e)}

    return {"query": query, "results": results}


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "best films 2024 awards"
    result = web_search(query)
    print(json.dumps(result, indent=2))
