"""
Scraper Runner — no LLM needed
================================
Runs scrapers/scrape_counties.py for one or more counties.
This is pure Python execution — no AI involvement.

Usage:
    python agents/scraper.py               # all counties
    python agents/scraper.py la
    python agents/scraper.py san_joaquin santa_clara
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
SCRAPER = PROJECT_ROOT / "scrapers" / "scrape_counties.py"


def main(counties: list[str]) -> None:
    cmd = ["python3", str(SCRAPER)] + counties
    label = ", ".join(counties) if counties else "all"
    print(f"[scraper] Running: {label}")
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if result.returncode != 0:
        print(f"[scraper] Exited with code {result.returncode}")
        sys.exit(result.returncode)
    print("[scraper] Done.")


if __name__ == "__main__":
    main(sys.argv[1:])
