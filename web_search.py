"""
AgentLens — DuckDuckGo Web Search Module
OpenAI web search ki jagah free DuckDuckGo use karta hai
"""

import requests
import urllib.parse


DDG_URL = "https://api.duckduckgo.com/"


def search_duckduckgo(query: str, max_results: int = 5) -> str:
    """
    DuckDuckGo se search karo aur results ek string mein wapas do.
    Yeh string OpenAI ko context ke tor pe di jati hai.
    """
    try:
        # DuckDuckGo Instant Answer API
        params = {
            "q":      query,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1",
        }
        r = requests.get(DDG_URL, params=params, timeout=10,
                         headers={"User-Agent": "AgentLens/1.0"})
        r.raise_for_status()
        data = r.json()

        results = []

        # Abstract (main answer)
        if data.get("AbstractText"):
            results.append(f"Summary: {data['AbstractText']}")

        # Related topics
        for topic in data.get("RelatedTopics", [])[:max_results]:
            if isinstance(topic, dict) and topic.get("Text"):
                results.append(f"- {topic['Text']}")

        # Answer
        if data.get("Answer"):
            results.append(f"Answer: {data['Answer']}")

        if results:
            return "\n".join(results)

        # Fallback: HTML scrape se snippet
        return _scrape_ddg(query, max_results)

    except Exception as e:
        return _scrape_ddg(query, max_results)


def _scrape_ddg(query: str, max_results: int = 5) -> str:
    """
    DuckDuckGo HTML search se snippets nikalo (fallback)
    """
    try:
        encoded = urllib.parse.quote_plus(query)
        url     = f"https://html.duckduckgo.com/html/?q={encoded}"

        r = requests.get(url, timeout=12, headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        })
        r.raise_for_status()

        # Simple text extraction without BeautifulSoup
        html  = r.text
        snippets = []

        # Find result snippets between <a class="result__snippet"> tags
        import re
        # Extract text from result snippets
        pattern = r'class="result__snippet"[^>]*>(.*?)</a>'
        matches = re.findall(pattern, html, re.DOTALL)

        # Also get result titles
        title_pattern = r'class="result__a"[^>]*>(.*?)</a>'
        titles = re.findall(title_pattern, html, re.DOTALL)

        # Clean HTML tags
        def clean(text):
            text = re.sub(r"<[^>]+>", "", text)
            text = text.replace("&amp;", "&").replace("&quot;", '"') \
                       .replace("&#x27;", "'").replace("&lt;", "<") \
                       .replace("&gt;", ">").replace("\n", " ").strip()
            return text

        for i, (title, snippet) in enumerate(zip(titles, matches)):
            if i >= max_results:
                break
            t = clean(title)
            s = clean(snippet)
            if t and s:
                snippets.append(f"{i+1}. {t}: {s}")

        if snippets:
            return "\n".join(snippets)

        return "Web search results not available. Use your training knowledge to recommend LLMs."

    except Exception as e:
        return f"Search failed ({e}). Use training knowledge to recommend LLMs."


def build_search_query(user_query: str) -> str:
    """
    User ke workflow se ek targeted search query banao
    """
    return f"best LLM models for {user_query} agentic AI workflow tool calling 2024 2025"