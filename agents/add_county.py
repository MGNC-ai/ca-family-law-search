"""
Add County Agent — local pipeline (qwen3 + mistral, no Claude tokens)
======================================================================
Full end-to-end pipeline to add a new California county:
  1. URL discovery   — DuckDuckGo + qwen3 finds court URLs
  2. Scraper update  — qwen3 writes a new scrape_<slug>() function
  3. Run scraper     — plain subprocess, no AI
  4. QA check        — mistral validates extracted data

Usage:
    python agents/add_county.py "Riverside County"
    python agents/add_county.py "Orange County"
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _local import run_local, save_output, MODELS, unload_model
from url_discovery import discover_county

PROJECT_ROOT = Path(__file__).parent.parent
SCRAPER_PATH = PROJECT_ROOT / "scrapers" / "scrape_counties.py"
DATA_DIR = PROJECT_ROOT / "data"

SCRAPER_SYSTEM = """You are a senior Python developer.
You write scraper functions for California Superior Court websites.
Follow the exact coding style and structure of the template provided.
Return only the raw Python function — no markdown fences, no explanation."""

QA_SYSTEM = """You are a QA engineer reviewing scraped legal data.
Given rule statistics, write a brief quality assessment.
Return JSON: {passed: bool, score: int (0-10), issues: [str], summary: str}
Return valid JSON only."""


def county_to_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def step1_discover_urls(county_name: str) -> dict:
    print("\n--- Step 1: URL Discovery ---")
    # qwen3 stays loaded (keep_alive=-1) — more work coming
    result = discover_county(county_name, keep_alive=-1)
    print(f"  index_url: {result.get('index_url')}")
    print(f"  pdf_url:   {result.get('family_law_pdf_url')}")
    return result


def step2_write_scraper(county_name: str, slug: str, url_info: dict) -> str:
    print("\n--- Step 2: Write scraper function ---")

    # Read the template function (scrape_santa_clara) from the scraper
    scraper_source = SCRAPER_PATH.read_text()
    # Extract scrape_santa_clara as the template
    match = re.search(
        r"(def scrape_santa_clara\(\).*?)(?=\ndef |\n# ---)",
        scraper_source, re.DOTALL
    )
    template_fn = match.group(1).strip() if match else ""

    index_url = url_info.get("index_url") or ""
    pdf_url = url_info.get("family_law_pdf_url") or ""

    prompt = (
        f"Write a Python scraper function `scrape_{slug}()` for {county_name} Superior Court.\n\n"
        f"Index URL: {index_url}\n"
        f"Known PDF URL: {pdf_url}\n\n"
        f"Use this function as your template — match its structure exactly:\n\n"
        f"{template_fn}\n\n"
        f"Save output using: save(\"{slug}\", \"{county_name}\", INDEX_URL, rules)\n"
        f"Return only the Python function code, no markdown."
    )

    fn_code = run_local(prompt=prompt, model=MODELS["code"],
                        system=SCRAPER_SYSTEM, keep_alive=0)  # last qwen3 call

    # Strip accidental markdown fences
    fn_code = fn_code.strip().removeprefix("```python").removeprefix("```").removesuffix("```").strip()
    return fn_code


def step3_insert_into_scraper(slug: str, slug_key: str, fn_code: str) -> bool:
    print("\n--- Step 3: Insert function into scraper ---")
    source = SCRAPER_PATH.read_text()

    if f"def scrape_{slug}()" in source:
        print(f"  scrape_{slug}() already exists — skipping insert.")
    else:
        insert_marker = "\nCOUNTIES = {"
        if insert_marker not in source:
            print("  [ERROR] Could not find insertion point in scraper.")
            return False
        new_source = source.replace(insert_marker, f"\n\n{fn_code}\n{insert_marker}")
        SCRAPER_PATH.write_text(new_source)
        print(f"  Inserted scrape_{slug}()")

    # Add to COUNTIES dict
    counties_match = re.search(r"(COUNTIES\s*=\s*\{[^}]+)\}", source, re.DOTALL)
    if counties_match and f'"{slug_key}"' not in source:
        old_dict = counties_match.group(0)
        new_entry = f'    "{slug_key}": scrape_{slug},\n}}'
        new_dict = old_dict.rstrip("}") + new_entry
        updated = SCRAPER_PATH.read_text().replace(old_dict, new_dict)
        SCRAPER_PATH.write_text(updated)
        print(f"  Added \"{slug_key}\" to COUNTIES dict")

    return True


def step4_run_scraper(slug_key: str) -> bool:
    print(f"\n--- Step 4: Run scraper for {slug_key} ---")
    result = subprocess.run(
        ["python3", str(SCRAPER_PATH), slug_key],
        cwd=str(PROJECT_ROOT)
    )
    return result.returncode == 0


def step5_qa(slug: str) -> dict:
    print("\n--- Step 5: QA check ---")
    data_file = DATA_DIR / f"{slug}.json"
    if not data_file.exists():
        return {"passed": False, "score": 0, "issues": ["data file not found"], "summary": "scraper failed"}

    payload = json.loads(data_file.read_text())
    rules = payload.get("rules", [])
    placeholders = [r for r in rules if r.get("title") in ("Fetch failed", "Index page content")]
    stats = {
        "county": payload.get("county"),
        "rule_count": len(rules),
        "placeholder_count": len(placeholders),
        "sample": [{"rule_number": r.get("rule_number"), "title": r.get("title"),
                    "content_preview": r.get("content", "")[:100]} for r in rules[:3]],
    }

    raw = run_local(
        prompt=f"QA this scraped dataset:\n{json.dumps(stats, indent=2)}",
        model=MODELS["fast"],
        system=QA_SYSTEM,
        keep_alive=0,  # last call — unload mistral
    )

    try:
        clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(clean)
    except Exception:
        return {"passed": False, "score": 0, "issues": ["QA parse error"], "summary": raw[:200]}


def main(county_name: str) -> None:
    slug = county_to_slug(county_name)
    slug_key = slug[: -len("_county")] if slug.endswith("_county") else slug

    print(f"Adding county : {county_name}")
    print(f"Slug          : {slug}")
    print(f"COUNTIES key  : {slug_key}")

    url_info = step1_discover_urls(county_name)
    fn_code = step2_write_scraper(county_name, slug, url_info)
    ok = step3_insert_into_scraper(slug, slug_key, fn_code)
    if not ok:
        print("[add_county] Aborting — scraper insert failed.")
        sys.exit(1)

    step4_run_scraper(slug_key)
    qa = step5_qa(slug)

    print("\n=== Result ===")
    print(f"Status  : {'PASS' if qa.get('passed') else 'NEEDS REVIEW'}")
    print(f"Score   : {qa.get('score')}/10")
    print(f"Summary : {qa.get('summary')}")
    if qa.get("issues"):
        print(f"Issues  : {', '.join(qa['issues'])}")

    save_output(str(PROJECT_ROOT / "outputs" / f"{slug}_add_county.json"),
                {"url_info": url_info, "qa": qa})


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python agents/add_county.py <County Name>")
        sys.exit(1)
    main(" ".join(sys.argv[1:]))
