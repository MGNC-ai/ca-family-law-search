"""
Project Orchestrator — CA Family Law Search
Runs agents in the correct order, batched by model to avoid reload churn.

Usage:
    python run.py qa                          # QA all counties
    python run.py scrape                      # re-scrape all counties
    python run.py scrape la san_joaquin       # re-scrape specific counties
    python run.py discover "Orange County"    # find URLs for a new county
    python run.py add "Orange County"         # full pipeline for a new county
    python run.py dev tasks/dev_001.md        # run a frontend/backend coding task
    python run.py dev tasks/dev_001.md --dry-run
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "agents"))


def cmd_scrape(counties: list[str]) -> None:
    from agents.scraper import main as scrape
    scrape(counties)


def cmd_qa(target: str | None = None) -> None:
    from agents._local import unload_model, MODELS
    print("[orchestrator] Unloading qwen3 before mistral QA...")
    unload_model(MODELS["code"])
    from agents.data_qa import main as qa
    qa(target, keep_alive=0)


def cmd_discover(counties: list[str]) -> None:
    from agents.url_discovery import main as discover
    discover(counties)


def cmd_add(county_name: str) -> None:
    from agents.add_county import main as add
    add(county_name)


def cmd_dev(spec_path: str, dry_run: bool = False) -> None:
    from agents.dev_agent import main as dev
    dev(spec_path, dry_run=dry_run)
    import subprocess
    subprocess.run(["afplay", "/System/Library/Sounds/Glass.aiff"], check=False)


COMMANDS = {
    "scrape":   (cmd_scrape,   "scrape [county...]          — run scraper (no AI)"),
    "qa":       (cmd_qa,       "qa [county_slug]            — validate data with mistral"),
    "discover": (cmd_discover, "discover <County>           — find court URLs with qwen3"),
    "add":      (cmd_add,      "add <County Name>           — full onboarding pipeline"),
    "dev":      (cmd_dev,      "dev <tasks/dev_*.md> [--dry-run] — code frontend/backend with qwen3"),
}


def usage() -> None:
    print("Usage: python run.py <command> [args]\n")
    print("Commands:")
    for _, desc in COMMANDS.values():
        print(f"  {desc}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        usage()
        sys.exit(1)

    cmd = sys.argv[1]
    args = sys.argv[2:]

    if cmd == "scrape":
        cmd_scrape(args)
    elif cmd == "qa":
        cmd_qa(args[0] if args else None)
    elif cmd == "discover":
        cmd_discover(args if args else ["all"])
    elif cmd == "add":
        cmd_add(" ".join(args))
    elif cmd == "dev":
        spec = next((a for a in args if not a.startswith("--")), None)
        if not spec:
            print("dev requires a task spec file, e.g.: python run.py dev tasks/dev_001.md")
            sys.exit(1)
        cmd_dev(spec, dry_run="--dry-run" in args)
