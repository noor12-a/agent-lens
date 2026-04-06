"""
AgentLens — Ollama Local Model Utilities
"""

import requests
from config import OLLAMA_BASE_URL

TOOL_CALLING_MODELS = {
    "llama3", "llama3.1", "llama3.2", "llama3.3",
    "mistral", "mixtral",
    "qwen2", "qwen2.5",
    "phi3", "phi4",
    "gemma2", "deepseek",
}


def is_ollama_running() -> bool:
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=4)
        return r.status_code == 200
    except:
        return False


def get_local_models() -> list:
    if not is_ollama_running():
        return []
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
        r.raise_for_status()
        raw = r.json().get("models", [])
    except:
        return []

    models = []
    for m in raw:
        name    = m.get("name", "unknown")
        details = m.get("details", {})
        params  = details.get("parameter_size", "Unknown")
        quant   = details.get("quantization_level", "N/A")
        size_gb = round(m.get("size", 0) / (1024 ** 3), 2)
        tools   = any(f in name.lower() for f in TOOL_CALLING_MODELS)

        # Build tool_calling_support string (same format as cloud models)
        if tools:
            tool_str = "Yes — supports function/tool calling for agentic workflows"
        else:
            tool_str = "No — limited or no native tool calling support"

        models.append({
            "llm_name":             name,
            "provider":             "Ollama (Local)",
            "description":          f"Locally installed open-source model ({params}) running via Ollama.",
            "parameters":           params,
            "key_features":         _get_features(name),
            "tool_calling_support": tool_str,
            "quantization":         quant,
            "size_gb":              size_gb,
            "cost_tier":            "Free",
        })
    return models


def _get_features(name: str) -> list:
    n = name.lower()
    feats = ["Local inference", "No API cost", "Data privacy"]
    if any(x in n for x in ["llama3", "llama3.1", "llama3.2"]):
        feats += ["Multi-turn reasoning", "Instruction following"]
    if "mistral" in n:
        feats += ["Fast inference", "Strong reasoning"]
    if "qwen" in n:
        feats += ["Multilingual", "Code generation"]
    if "phi" in n:
        feats += ["Lightweight", "Fast responses"]
    if "deepseek" in n:
        feats += ["Code generation", "Strong reasoning"]
    return feats


def score_local_models(models: list, query: str) -> list:
    q = query.lower()
    scored = []
    for m in models:
        score = 50
        if "Yes" in m["tool_calling_support"]:
            score += 20
        n = m["llm_name"].lower()
        if "coding" in q and ("qwen" in n or "deepseek" in n): score += 15
        if "fast"   in q and ("phi"  in n or "mistral" in n):  score += 10
        if "reasoning" in q and ("llama" in n or "qwen" in n): score += 10
        p = m["parameters"].lower()
        if "70b" in p or "72b" in p:   score += 10
        elif "32b" in p or "34b" in p: score += 7
        elif "13b" in p or "14b" in p: score += 4
        scored.append({**m, "suitability_score": min(score, 95)})
    return sorted(scored, key=lambda x: x["suitability_score"], reverse=True)


def test_model(model_name: str, prompt: str) -> str:
    if not is_ollama_running():
        return "Ollama nahi chal raha!"
    try:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": model_name, "prompt": prompt, "stream": False},
            timeout=60,
        )
        r.raise_for_status()
        return r.json().get("response", "Koi response nahi.")
    except requests.exceptions.Timeout:
        return "Timeout! Model load ho raha hoga, dobara try karo."
    except Exception as e:
        return f"Error: {e}"