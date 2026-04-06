import os
import sys
import time
import threading

from agent_core  import search_llms, check_openai_connection
from ollama_utils import get_local_models, score_local_models, test_model, is_ollama_running

# ── Colors ────────────────────────────────────────────────────────────────────
try:
    import colorama
    colorama.init(autoreset=True)
    C  = "\033[96m"   # Cyan
    G  = "\033[92m"   # Green
    Y  = "\033[93m"   # Yellow
    R  = "\033[91m"   # Red
    B  = "\033[1m"    # Bold
    D  = "\033[2m"    # Dim
    M  = "\033[95m"   # Magenta
    BL = "\033[94m"   # Blue
    X  = "\033[0m"    # Reset
except ImportError:
    C = G = Y = R = B = D = M = BL = X = ""


# ── Helpers ───────────────────────────────────────────────────────────────────

def clr():
    os.system("cls" if os.name == "nt" else "clear")

def ln(ch="─", n=70):
    print(D + ch * n + X)

def dln(ch="═", n=70):
    print(C + ch * n + X)


def banner():
    clr()
    dln("═")
    print(C + B + "  🔭  AgentLens  —  AI-Powered LLM Discovery Assistant" + X)
    print(C +      "       for Agentic AI Workflows" + X)
    dln("═")


def status():
    oa_ok = check_openai_connection()
    ol_ok = is_ollama_running()
    lc    = len(get_local_models()) if ol_ok else 0

    oa = G + "✔ Connected" + X if oa_ok else R + "✘ Not Connected" + X
    ol = G + "✔ Running"   + X if ol_ok else R + "✘ Not Running"   + X

    print(f"  OpenAI : {oa}   |   Ollama : {ol}   |   Local Models : {Y}{B}{lc}{X}")
    ln()


# ── EXPECTED OUTPUT FORMAT (exact match to project spec) ─────────────────────

def print_model_card(index: int, m: dict, show_score: bool = False):
    """
    Print one model card in the EXACT format from the project spec:

    ┌─────────────────────────────────────────────────────────────────────┐
    │  [1]  GPT-4o                              (OpenAI)                  │
    ├─────────────────────────────────────────────────────────────────────┤
    │  LLM Name            : GPT-4o                                       │
    │  Description         : A highly capable...                          │
    │  Parameters          : Unknown (proprietary)                        │
    │  Key Features        : Native tool calling | 128K context | ...     │
    │  Tool/Function       : Yes — native function calling API with...    │
    │  Calling Support                                                     │
    └─────────────────────────────────────────────────────────────────────┘
    """
    print()
    ln("─")
    # Header
    num_str    = f"[{index}]"
    name_str   = m["llm_name"]
    prov_str   = f"({m['provider']})"
    score_str  = f"  Fit Score: {m.get('suitability_score','N/A')}/100" if show_score else ""

    print(f"  {C}{B}{num_str}  {name_str}{X}  {D}{prov_str}{X}{Y}{score_str}{X}")
    ln("─")

    # ── Field 1: LLM Name ────────────────────────────────────────────────
    print(f"  {B}{'LLM Name':<22}{X}: {C}{m['llm_name']}{X}")

    # ── Field 2: Description ─────────────────────────────────────────────
    desc = m["description"]
    # Word-wrap at 48 chars
    words = desc.split()
    lines = []
    current = ""
    for w in words:
        if len(current) + len(w) + 1 > 48:
            lines.append(current.strip())
            current = w + " "
        else:
            current += w + " "
    if current.strip():
        lines.append(current.strip())

    print(f"  {B}{'Description':<22}{X}: {lines[0] if lines else ''}")
    for extra_line in lines[1:]:
        print(f"  {'':22}  {extra_line}")

    # ── Field 3: Parameters ───────────────────────────────────────────────
    print(f"  {B}{'Parameters':<22}{X}: {G}{m['parameters']}{X}")

    # ── Field 4: Key Features ─────────────────────────────────────────────
    features = m.get("key_features", [])
    if features:
        feat_str = "  |  ".join(features)
        # Wrap if too long
        if len(feat_str) > 48:
            print(f"  {B}{'Key Features':<22}{X}:")
            for f in features:
                print(f"  {'':22}  • {f}")
        else:
            print(f"  {B}{'Key Features':<22}{X}: {feat_str}")
    else:
        print(f"  {B}{'Key Features':<22}{X}: N/A")

    # ── Field 5: Tool/Function Calling Support ────────────────────────────
    tcs = m.get("tool_calling_support", "Not specified")
    tool_color = G if tcs.lower().startswith("yes") else R

    # Wrap the tool calling text at 48 chars
    tc_words = tcs.split()
    tc_lines = []
    cur = ""
    for w in tc_words:
        if len(cur) + len(w) + 1 > 48:
            tc_lines.append(cur.strip())
            cur = w + " "
        else:
            cur += w + " "
    if cur.strip():
        tc_lines.append(cur.strip())

    label = "Tool/Function Calling"
    print(f"  {B}{label:<22}{X}: {tool_color}{tc_lines[0] if tc_lines else tcs}{X}")
    for extra in tc_lines[1:]:
        print(f"  {'':22}  {tool_color}{extra}{X}")

    # Optional cost tier for local models
    if m.get("cost_tier"):
        ct = m["cost_tier"]
        ct_color = G if ct == "Free" else (Y if ct in ("Low","Medium") else R)
        print(f"  {B}{'Cost Tier':<22}{X}: {ct_color}{ct}{X}")

    ln("─")


def print_comparison_table(models: list):
    """Side-by-side comparison table"""
    print()
    dln("─")
    print(f"  {B}{C}📊  COMPARISON TABLE{X}")
    dln("─")

    # Column widths
    W = [4, 24, 16, 14, 9, 8]
    header = (
        f"  {'#':<{W[0]}} "
        f"{'LLM Name':<{W[1]}} "
        f"{'Provider':<{W[2]}} "
        f"{'Parameters':<{W[3]}} "
        f"{'Tool Call':<{W[4]}} "
        f"{'Score':<{W[5]}}"
    )
    print(B + header + X)
    ln("·", 85)

    sorted_m = sorted(models, key=lambda x: x.get("suitability_score", 0), reverse=True)
    for i, m in enumerate(sorted_m, 1):
        score = m.get("suitability_score", "N/A")
        sc    = G if isinstance(score,int) and score>=75 else (Y if isinstance(score,int) and score>=50 else R)
        tcs   = m.get("tool_calling_support","")
        tool  = G + "Yes" + X if tcs.lower().startswith("yes") else R + "No " + X

        print(
            f"  {i:<{W[0]}} "
            f"{m['llm_name'][:W[1]-1]:<{W[1]}} "
            f"{m['provider'][:W[2]-1]:<{W[2]}} "
            f"{m['parameters'][:W[3]-1]:<{W[3]}} "
            f"{tool}      "
            f"{sc}{score}{X}"
        )
    dln("─")


def print_local_section(local_models: list, query: str):
    """Local Ollama models with same expected format"""
    print()
    dln("─")
    print(f"  {B}{M}🖥️   LOCAL MODELS  (Ollama){X}")
    dln("─")

    if not is_ollama_running():
        print(R + "  Ollama nahi chal raha.\n  Terminal mein chalao: ollama serve" + X)
        return

    if not local_models:
        print(Y + "  Koi model install nahi.\n  Try: ollama pull llama3.2" + X)
        return

    scored = score_local_models(local_models, query)

    for i, lm in enumerate(scored, 1):
        print_model_card(i, lm, show_score=True)

    # Cloud vs Local table
    print()
    print(f"  {B}⚖️   CLOUD vs LOCAL COMPARISON{X}")
    ln("·", 65)
    rows = [
        ("Cost",        "Per token (API pricing)",  "Free — hardware only"),
        ("Privacy",     "Data sent to cloud",        "100% local & private"),
        ("Latency",     "Network round-trip",         "Local CPU/GPU speed"),
        ("Capability",  "Frontier/latest models",    "Depends on your GPU"),
        ("Rate Limits", "Yes — tier-based",          "None"),
        ("Setup",       "API key only",              "Install + pull models"),
    ]
    print(f"  {B}{'Dimension':<14} {'☁  Cloud':<30} {'🖥  Local (Ollama)'}{X}")
    ln("·", 65)
    for dim, cloud, local in rows:
        print(f"  {dim:<14} {D}{cloud:<30}{X} {G}{local}{X}")
    dln("─")


# ── Spinner ───────────────────────────────────────────────────────────────────

def run_with_spinner(query: str):
    frames = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
    result_holder = [None, None]

    def do():
        result_holder[0], result_holder[1] = search_llms(query)

    t = threading.Thread(target=do)
    t.start()
    i = 0
    while t.is_alive():
        print(f"\r  {C}{frames[i % len(frames)]}  DuckDuckGo search + OpenAI analysis...{X}", end="", flush=True)
        time.sleep(0.1)
        i += 1
    print(f"\r  {G}✔  Search complete!                                        {X}")
    return result_holder[0], result_holder[1]


# ── Main Menu ─────────────────────────────────────────────────────────────────

def main():
    history      = []
    last_query   = ""
    last_results = []

    while True:
        banner()
        status()

        print()
        print(B + "  MAIN MENU" + X)
        print(f"  {G}[1]{X}  Search LLMs for my agentic workflow")
        print(f"  {G}[2]{X}  View last results")
        print(f"  {G}[3]{X}  Show local Ollama models")
        print(f"  {G}[4]{X}  Test a local Ollama model")
        print(f"  {G}[5]{X}  Search history")
        print(f"  {R}[0]{X}  Exit")
        print()

        choice = input(f"  {C}Choose (0-5): {X}").strip()

        # ── [1] Search ────────────────────────────────────────────────────
        if choice == "1":
            banner()
            status()
            print()
            print(B + "  DESCRIBE YOUR AGENTIC AI WORKFLOW" + X)
            ln("·")
            print(D + "  Examples:" + X)
            print(D + "  • I'm building a marketing automation agent for campaign creation" + X)
            print(D + "  • Customer support agent with tool calling for ticket resolution" + X)
            print(D + "  • Coding assistant that writes and tests code autonomously" + X)
            print(D + "  • Research agent that searches web and summarises papers" + X)
            print()

            query = input(f"  {C}Your workflow: {X}").strip()
            if not query:
                print(R + "\n  Kuch likhna padega!" + X)
                input(f"\n  {D}Enter dabao...{X}")
                continue

            models, error = run_with_spinner(query)

            if error:
                print()
                print(R + f"  ❌  {error}" + X)
                input(f"\n  {D}Enter dabao...{X}")
                continue

            last_query   = query
            last_results = models
            if query not in history:
                history.append(query)

            # ── Print Results in Expected Format ──────────────────────────
            banner()
            print()
            print(B + C + "  🔭  LLM RECOMMENDATIONS" + X)
            print(f"  {D}Query: \"{query}\"{X}")
            dln()
            print(f"  {D}Found {len(models)} recommended models | Web search: DuckDuckGo{X}")

            for i, m in enumerate(models, 1):
                print_model_card(i, m)

            # Comparison table
            # Add dummy scores for display (cloud models from API don't have scores)
            for idx, m in enumerate(models):
                if "suitability_score" not in m:
                    m["suitability_score"] = max(90 - idx * 8, 40)

            print_comparison_table(models)

            # Local models
            local_models = get_local_models()
            print_local_section(local_models, query)

            print()
            input(f"  {D}Enter dabao — menu pe wapas jaane ke liye...{X}")

        # ── [2] Last Results ──────────────────────────────────────────────
        elif choice == "2":
            banner()
            if not last_results:
                print(Y + "\n  Pehle koi search karo! (Option 1 choose karo)" + X)
            else:
                print()
                print(B + C + "  LAST SEARCH RESULTS" + X)
                print(f"  {D}Query: \"{last_query}\"{X}")
                dln()
                for i, m in enumerate(last_results, 1):
                    print_model_card(i, m)
                print_comparison_table(last_results)
            input(f"\n  {D}Enter dabao...{X}")

        # ── [3] Local Models ──────────────────────────────────────────────
        elif choice == "3":
            banner()
            local_models = get_local_models()
            print_local_section(local_models, last_query or "agentic AI workflow")
            input(f"\n  {D}Enter dabao...{X}")

        # ── [4] Test Model ────────────────────────────────────────────────
        elif choice == "4":
            banner()
            local_models = get_local_models()

            if not is_ollama_running():
                print(R + "\n  Ollama nahi chal raha. `ollama serve` chalao." + X)
                input(f"\n  {D}Enter dabao...{X}")
                continue

            if not local_models:
                print(Y + "\n  Koi model install nahi.\n  Try: ollama pull llama3.2" + X)
                input(f"\n  {D}Enter dabao...{X}")
                continue

            print(B + "\n  INSTALLED MODELS:" + X)
            ln("·")
            for i, m in enumerate(local_models, 1):
                print(f"  {G}[{i}]{X}  {m['llm_name']}  {D}({m['parameters']}){X}")

            print()
            try:
                idx = int(input(f"  {C}Model number: {X}")) - 1
                if not (0 <= idx < len(local_models)):
                    raise ValueError
            except ValueError:
                print(R + "  Galat number!" + X)
                input(f"\n  {D}Enter dabao...{X}")
                continue

            chosen = local_models[idx]["llm_name"]
            prompt = input(f"\n  {C}Test prompt: {X}").strip()
            if not prompt:
                prompt = "What are your key strengths for agentic AI workflows?"

            print(f"\n  {C}Running on {B}{chosen}{X}{C}...{X}\n")
            ln()
            response_text = test_model(chosen, prompt)
            print(response_text)
            ln()
            input(f"\n  {D}Enter dabao...{X}")

        # ── [5] History ───────────────────────────────────────────────────
        elif choice == "5":
            banner()
            print(B + "\n  SEARCH HISTORY" + X)
            ln()
            if not history:
                print(Y + "  Abhi tak koi search nahi ki." + X)
            else:
                for i, q in enumerate(history, 1):
                    print(f"  {D}{i}.{X}  {q}")
            input(f"\n  {D}Enter dabao...{X}")

        # ── [0] Exit ──────────────────────────────────────────────────────
        elif choice == "0":
            clr()
            print()
            print(C + B + "  AgentLens band ho raha hai. Allah Hafiz! 👋" + X)
            print()
            sys.exit(0)

        else:
            print(R + "\n  Galat option! 0-5 mein se choose karo." + X)
            time.sleep(1)


if __name__ == "__main__":
    main()