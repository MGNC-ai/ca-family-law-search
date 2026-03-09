"""
dev_agent.py — Frontend / backend coding agent powered by qwen3.

Claude Code writes a task spec → this agent calls qwen3 → applies code changes.

Task spec format (tasks/dev_*.md):
------------------------------------
# Task: <short title>
File: <path relative to project root>
Action: append | replace | rewrite

## Context
<paste the relevant existing code or describe what's there>

## Instructions
<exact description of what to write or change>
------------------------------------

Actions:
  append   — qwen3 generates new content; agent appends it to the file.
  replace  — qwen3 generates OLD/NEW pairs; agent applies each substitution.
  rewrite  — qwen3 generates the complete new file content.

Usage:
    python3 agents/dev_agent.py tasks/dev_001.md
    python3 agents/dev_agent.py tasks/dev_001.md --dry-run
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _local import run_local, MODELS

PROJECT_ROOT = Path(__file__).parent.parent

SYSTEM_PROMPT = """\
You are an expert software engineer. You write clean, minimal code exactly as instructed.
Output ONLY code — no explanations, no markdown prose, no commentary outside of code comments.
Follow the output format specified in the prompt precisely."""


def parse_task(spec: str) -> dict:
    """Parse a task spec and return a dict with keys: title, file, action, context, instructions."""
    lines = spec.strip().splitlines()
    task = {"title": "", "file": "", "action": "", "context": "", "instructions": ""}

    # First line: # Task: <title>
    for line in lines:
        if line.startswith("# Task:"):
            task["title"] = line.removeprefix("# Task:").strip()
            break

    # Key: Value pairs before first ##
    for line in lines:
        if line.startswith("File:"):
            task["file"] = line.removeprefix("File:").strip()
        elif line.startswith("Action:"):
            task["action"] = line.removeprefix("Action:").strip().lower()

    # ## Context and ## Instructions sections
    current = None
    buf = []
    for line in lines:
        if line.startswith("## Context"):
            if current and buf:
                task[current] = "\n".join(buf).strip()
            current = "context"
            buf = []
        elif line.startswith("## Instructions"):
            if current and buf:
                task[current] = "\n".join(buf).strip()
            current = "instructions"
            buf = []
        elif current:
            buf.append(line)
    if current and buf:
        task[current] = "\n".join(buf).strip()

    return task


def build_prompt(task: dict) -> str:
    action = task["action"]
    fname = task["file"]
    ext = Path(fname).suffix

    if action == "append":
        return f"""\
Task: {task['title']}
File: {fname}

EXISTING CODE (for context — do NOT repeat this):
```{ext.lstrip('.')}
{task['context']}
```

INSTRUCTIONS:
{task['instructions']}

OUTPUT FORMAT:
Output ONLY the new code to append. Wrap it in triple backticks with the file extension.
Example:
```{ext.lstrip('.')}
/* new content here */
```
"""

    elif action == "replace":
        return f"""\
Task: {task['title']}
File: {fname}

EXISTING CODE:
```{ext.lstrip('.')}
{task['context']}
```

INSTRUCTIONS:
{task['instructions']}

OUTPUT FORMAT:
Output one or more REPLACE blocks. Each block has this exact structure:

<<<OLD>>>
<exact existing text to find>
<<<NEW>>>
<replacement text>
<<<END>>>

Output ONLY these blocks, nothing else.
"""

    elif action == "rewrite":
        return f"""\
Task: {task['title']}
File: {fname}

EXISTING CODE:
```{ext.lstrip('.')}
{task['context']}
```

INSTRUCTIONS:
{task['instructions']}

OUTPUT FORMAT:
Output the COMPLETE new file content. Wrap it in triple backticks with the file extension.
```{ext.lstrip('.')}
<entire file here>
```
"""
    else:
        raise ValueError(f"Unknown action: {action!r}. Use append | replace | rewrite.")


def extract_fenced(text: str, ext: str) -> str:
    """Extract content from the first fenced code block."""
    # Try with extension hint first, then any fence
    for pattern in [
        rf"```{re.escape(ext.lstrip('.'))}\n(.*?)```",
        r"```\w*\n(.*?)```",
        r"```(.*?)```",
    ]:
        m = re.search(pattern, text, re.DOTALL)
        if m:
            return m.group(1)
    return text.strip()


def extract_replace_blocks(text: str) -> list[tuple[str, str]]:
    """Parse <<<OLD>>>...<<<NEW>>>...<<<END>>> blocks."""
    pattern = re.compile(
        r"<<<OLD>>>\n(.*?)<<<NEW>>>\n(.*?)<<<END>>>",
        re.DOTALL,
    )
    return [(m.group(1), m.group(2)) for m in pattern.finditer(text)]


def apply_changes(task: dict, raw_output: str, dry_run: bool) -> None:
    target = PROJECT_ROOT / task["file"]
    action = task["action"]
    ext = target.suffix

    if action == "append":
        new_content = extract_fenced(raw_output, ext)
        if dry_run:
            print(f"\n[dry-run] Would append to {target}:\n{new_content}\n")
            return
        with target.open("a") as f:
            f.write("\n" + new_content + "\n")
        print(f"[appended] {target}")

    elif action == "replace":
        blocks = extract_replace_blocks(raw_output)
        if not blocks:
            print("[warn] No <<<OLD>>>...<<<END>>> blocks found in output. Dumping raw output:")
            print(raw_output)
            return
        existing = target.read_text()
        for old, new in blocks:
            if old not in existing:
                print(f"[warn] Could not find OLD text in {target}:\n{old!r}")
                continue
            existing = existing.replace(old, new, 1)
            print(f"[replaced] 1 block in {target}")
        if dry_run:
            print(f"\n[dry-run] Result would be:\n{existing[:2000]}\n")
            return
        target.write_text(existing)

    elif action == "rewrite":
        new_content = extract_fenced(raw_output, ext)
        if dry_run:
            print(f"\n[dry-run] Would rewrite {target} ({len(new_content)} chars)\n")
            return
        target.write_text(new_content)
        print(f"[rewritten] {target}")


def main(spec_path: str, dry_run: bool = False) -> None:
    spec = Path(spec_path).read_text()
    task = parse_task(spec)

    print(f"[dev] Task : {task['title']}")
    print(f"[dev] File : {task['file']}")
    print(f"[dev] Action: {task['action']}")

    prompt = build_prompt(task)
    print("[dev] Calling qwen3…")
    raw = run_local(prompt, model=MODELS["code"], system=SYSTEM_PROMPT, keep_alive=-1)

    # Save raw output for review
    out_dir = PROJECT_ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    slug = Path(spec_path).stem
    (out_dir / f"{slug}_raw.txt").write_text(raw)
    print(f"[dev] Raw output saved to outputs/{slug}_raw.txt")

    apply_changes(task, raw, dry_run)
    print("[dev] Done.")


if __name__ == "__main__":
    args = sys.argv[1:]
    dry = "--dry-run" in args
    paths = [a for a in args if not a.startswith("--")]
    if not paths:
        print("Usage: python3 agents/dev_agent.py tasks/dev_001.md [--dry-run]")
        sys.exit(1)
    main(paths[0], dry_run=dry)
