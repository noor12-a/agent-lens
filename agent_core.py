"""
AgentLens — Core AI Engine
DuckDuckGo se web search karta hai, phir OpenAI se structured recommendations leta hai.
"""

import json
import re
import openai
from config     import OPENAI_API_KEY, OPENAI_MODEL, SYSTEM_PROMPT, MAX_RESULTS
from web_search import search_duckduckgo, build_search_query


def _get_client():
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY .env mein set nahi hai!")
    return openai.OpenAI(api_key=OPENAI_API_KEY)


def search_llms(query: str):
    """
    1. DuckDuckGo se web search karo
    2. Results OpenAI ko context ke tor pe do
    3. Structured JSON recommendations lo

    Returns: (models_list, error_message)
    """
    # ── Step 1: DuckDuckGo Web Search ─────────────────────────────────────
    search_query   = build_search_query(query)
    web_results    = search_duckduckgo(search_query, max_results=6)

    # ── Step 2: OpenAI call with web context ──────────────────────────────
    client = _get_client()

    user_message = f"""
User's Agentic Workflow:
{query}

Web Search Results (DuckDuckGo — use this to inform your recommendations):
{web_results}

Based on the workflow description and web search results above,
recommend the best LLMs. Return ONLY the JSON array as specified.
"""

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system",  "content": SYSTEM_PROMPT},
                {"role": "user",    "content": user_message},
            ],
            temperature=0.3,
        )

        raw_text = response.choices[0].message.content or ""

        if not raw_text:
            return [], "OpenAI se koi response nahi mila."

        models = _parse_response(raw_text)

        if not models:
            return [], f"JSON parse nahi hua.\n\nRaw response:\n{raw_text[:400]}"

        return models[:MAX_RESULTS], None

    except openai.AuthenticationError:
        return [], "OpenAI API key galat hai! .env check karo."
    except openai.RateLimitError:
        return [], "Rate limit! Thodi der baad try karo."
    except openai.APIConnectionError:
        return [], "Internet connection check karo."
    except Exception as e:
        return [], f"Error: {type(e).__name__}: {e}"


# ── Parsing ───────────────────────────────────────────────────────────────────

def _parse_response(text: str) -> list:
    """JSON array nikalo — 3 tarike try karta hai"""

    # Try 1: direct JSON
    try:
        data = json.loads(text.strip())
        if isinstance(data, list):
            return [_normalise(m) for m in data if isinstance(m, dict)]
    except:
        pass

    # Try 2: markdown fences hatao
    cleaned = re.sub(r"```(?:json)?", "", text).strip().rstrip("`")
    try:
        data = json.loads(cleaned)
        if isinstance(data, list):
            return [_normalise(m) for m in data if isinstance(m, dict)]
    except:
        pass

    # Try 3: [...] block dhundho
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            if isinstance(data, list):
                return [_normalise(m) for m in data if isinstance(m, dict)]
        except:
            pass

    return []


def _normalise(m: dict) -> dict:
    """Ensure all required fields exist with defaults"""
    return {
        "llm_name":            m.get("llm_name")            or m.get("name", "Unknown Model"),
        "provider":            m.get("provider",              "Unknown"),
        "description":         m.get("description",           "No description available."),
        "parameters":          m.get("parameters",            "Unknown"),
        "key_features":        m.get("key_features",          []),
        "tool_calling_support":m.get("tool_calling_support")  or m.get("tool_calling_details", "Not specified"),
    }


def check_openai_connection() -> bool:
    if not OPENAI_API_KEY:
        return False
    try:
        _get_client().models.list()
        return True
    except:
        return False