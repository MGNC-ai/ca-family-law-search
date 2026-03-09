"""
Data QA Agent — local mistral:7b
=================================
Reads county JSON files in data/, computes stats in Python, then asks
mistral to interpret them and produce a quality report.

Usage:
    python agents/data_qa.py              # all counties
    python agents/data_qa.py la_county   # single file
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _local import run_local, save_output, MODELS, unload_model

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"

SYSTEM_PROMPT = """You are a QA engineer reviewing scraped legal data.
You receive statistics about county court rule datasets.
Write a concise markdown quality report with:
- Summary table: | County | Rules | Empty | Short | Duplicates | Status |
- Issues Found section
- Recommendations section
Be direct. Flag anything that looks like a scraper failure."""


def compute_stats(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text())
    except Exception as e:
        return {"file": path.name, "error": str(e)}

    rules = payload.get("rules", [])
    empty = [r for r in rules if not r.get("title", "").strip() or not r.get("content", "").strip()]
    short = [r for r in rules if len(r.get("content", "")) < 50]
    placeholders = [r for r in rules if r.get("title", "") in ("Fetch failed", "Index page content", "Full text")]
    seen, dupes = set(), []
    for r in rules:
        rn = r.get("rule_number", "")
        if rn and rn in seen:
            dupes.append(rn)
        seen.add(rn)

    samples = [
        {"rule_number": r.get("rule_number", ""), "title": r.get("title", ""),
         "content_preview": r.get("content", "")[:120]}
        for r in rules[:3]
    ]

    return {
        "file": path.name,
        "county": payload.get("county", path.stem),
        "last_scraped": payload.get("last_scraped", "unknown"),
        "rule_count": len(rules),
        "empty_count": len(empty),
        "short_count": len(short),
        "placeholder_count": len(placeholders),
        "duplicate_rule_numbers": dupes,
        "sample_rules": samples,
    }


def main(target: str | None = None, keep_alive: int = -1) -> None:
    if target:
        files = [DATA_DIR / f"{target}.json"]
    else:
        files = sorted(DATA_DIR.glob("*.json"))

    if not files:
        print("No data files found.")
        return

    stats = [compute_stats(f) for f in files]
    print(f"[data_qa] Computed stats for {len(stats)} county file(s)")

    prompt = (
        "Here are the computed statistics for each county's scraped rule dataset.\n"
        "Write a quality report:\n\n"
        + json.dumps(stats, indent=2)
    )

    report = run_local(prompt=prompt, model=MODELS["fast"],
                       system=SYSTEM_PROMPT, keep_alive=keep_alive)

    report_path = PROJECT_ROOT / "outputs" / "qa_report.md"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_text(report)
    print(f"[data_qa] Report saved → {report_path}")
    print("\n" + report)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else None
    main(target, keep_alive=0)
