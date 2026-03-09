"""
URL Discovery Agent — qwen3:30b-a3b
=====================================
Searches for working Superior Court URLs for one or more CA counties.
Uses DuckDuckGo (no API key) + requests for verification + qwen3 to extract structure.

Usage:
    python agents/url_discovery.py "Riverside County"
    python agents/url_discovery.py "Orange County" "Alameda County"
    python agents/url_discovery.py all   # re-discovers all counties in data/
"""

import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from _local import run_local, save_output, MODELS, unload_model

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_FILE = str(PROJECT_ROOT / "agents" / "discovered_urls.json")

SYSTEM_PROMPT = """You are a legal research assistant.
Given web search results for a California Superior Court, extract the best URLs.
Return valid JSON only — no markdown, no explanation.
Schema: {"county": str, "index_url": str, "family_law_pdf_url": str|null, "notes": str}"""


def ddg_search(query: str, max_results: int = 6) -> list[dict]:
    """Search DuckDuckGo using the HTML endpoint — no API key needed."""
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results))
    except ImportError:
        print("[url_discovery] duckduckgo_search not installed. Run: pip install duckduckgo-search")
        return []


def verify_url(url: str, timeout: int = 10) -> bool:
    """Return True if URL responds with HTTP 2xx."""
    try:
        resp = requests.head(url, timeout=timeout, allow_redirects=True,
                             headers={"User-Agent": "Mozilla/5.0"})
        return resp.status_code < 400
    except Exception:
        return False


def discover_county(county_name: str, keep_alive: int = -1) -> dict:
    print(f"\n[url_discovery] Searching: {county_name}")

    query = f"{county_name} Superior Court family law local rules California site:courts.ca.gov OR filetype:pdf"
    results = ddg_search(query)

    if not results:
        # Fallback query without site restriction
        results = ddg_search(f"{county_name} Superior Court local rules California family law PDF")

    if not results:
        print(f"  [WARN] No search results for {county_name}")
        return {"county": county_name, "index_url": None, "family_law_pdf_url": None,
                "notes": "No search results found"}

    # Build a compact summary of results to pass to the LLM
    results_text = "\n".join(
        f"- {r.get('title', '')}: {r.get('href', '')} — {r.get('body', '')[:100]}"
        for r in results
    )

    prompt = (
        f"County: {county_name}\n\n"
        f"Web search results:\n{results_text}\n\n"
        f"Extract the best index URL and family law PDF URL for this county's Superior Court local rules. "
        f"Return JSON matching the schema exactly."
    )

    raw = run_local(prompt=prompt, model=MODELS["code"],
                    system=SYSTEM_PROMPT, keep_alive=keep_alive)

    try:
        # Strip any accidental markdown fences
        clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        result = json.loads(clean)
    except Exception:
        result = {"county": county_name, "index_url": None,
                  "family_law_pdf_url": None, "notes": raw[:200]}

    # Verify URLs actually respond
    for key in ("index_url", "family_law_pdf_url"):
        url = result.get(key)
        if url:
            ok = verify_url(url)
            result[f"{key}_verified"] = ok
            status = "OK" if ok else "DEAD"
            print(f"  {key}: {url} [{status}]")
        time.sleep(0.5)

    return result


def main(targets: list[str]) -> None:
    if targets == ["all"]:
        targets = [
            json.loads(p.read_text()).get("county", p.stem)
            for p in sorted(DATA_DIR.glob("*.json"))
        ]

    if not targets:
        print("No targets specified.")
        return

    results = []
    for i, county in enumerate(targets):
        is_last = (i == len(targets) - 1)
        keep_alive = 0 if is_last else -1
        result = discover_county(county, keep_alive=keep_alive)
        results.append(result)

    save_output(OUTPUT_FILE, results)
    print(f"\n[url_discovery] Saved {len(results)} result(s) → {OUTPUT_FILE}")


if __name__ == "__main__":
    args = sys.argv[1:] or ["Los Angeles County"]
    main(args)
