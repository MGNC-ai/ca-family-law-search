"""
FastAPI backend for CA Family Law search.

Run:
    uvicorn main:app --reload --port 8000
"""

import json
import re
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

DATA_DIR = Path(__file__).parent.parent / "data"

app = FastAPI(title="CA Family Law Search", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory index built at startup
# ---------------------------------------------------------------------------

class Rule(BaseModel):
    county: str
    county_slug: str
    source_url: str
    rule_number: str
    title: str
    content: str


_rules: list[Rule] = []


def _load_data() -> None:
    _rules.clear()
    for path in sorted(DATA_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text())
        except Exception:
            continue
        county = payload.get("county", path.stem)
        source_url = payload.get("source_url", "")
        for rule in payload.get("rules", []):
            _rules.append(
                Rule(
                    county=county,
                    county_slug=path.stem,
                    source_url=source_url,
                    rule_number=rule.get("rule_number", ""),
                    title=rule.get("title", ""),
                    content=rule.get("content", ""),
                )
            )
    print(f"Loaded {len(_rules)} rules from {DATA_DIR}")


@app.on_event("startup")
def on_startup() -> None:
    _load_data()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

class SearchResult(BaseModel):
    county: str
    county_slug: str
    source_url: str
    rule_number: str
    title: str
    snippet: str
    score: int  # simple relevance count


class SearchResponse(BaseModel):
    query: str
    county: Optional[str]
    total: int
    results: list[SearchResult]


def _snippet(text: str, query: str, window: int = 200) -> str:
    """Return a short excerpt around the first match of any query term."""
    terms = query.lower().split()
    lower = text.lower()
    pos = -1
    for term in terms:
        idx = lower.find(term)
        if idx != -1:
            pos = idx
            break
    if pos == -1:
        return text[:window].strip()
    start = max(0, pos - window // 2)
    end = min(len(text), start + window)
    excerpt = text[start:end].strip()
    if start > 0:
        excerpt = "…" + excerpt
    if end < len(text):
        excerpt = excerpt + "…"
    return excerpt


def _score(rule: Rule, terms: list[str]) -> int:
    haystack = f"{rule.rule_number} {rule.title} {rule.content}".lower()
    return sum(haystack.count(t) for t in terms)


@app.get("/api/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=2, description="Search query"),
    county: Optional[str] = Query(None, description="Filter by county slug, e.g. la_county"),
    limit: int = Query(20, ge=1, le=100),
):
    terms = [t for t in re.split(r"\s+", q.lower()) if t]
    candidates = _rules if county is None else [r for r in _rules if r.county_slug == county]

    scored = []
    for rule in candidates:
        s = _score(rule, terms)
        if s > 0:
            scored.append((s, rule))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [
        SearchResult(
            county=r.county,
            county_slug=r.county_slug,
            source_url=r.source_url,
            rule_number=r.rule_number,
            title=r.title,
            snippet=_snippet(r.content, q),
            score=s,
        )
        for s, r in scored[:limit]
    ]

    return SearchResponse(query=q, county=county, total=len(scored), results=results)


@app.get("/api/rules")
def all_rules(county: Optional[str] = Query(None, description="Filter by county slug")):
    """Return all rules for browse view, optionally filtered by county."""
    candidates = _rules if county is None else [r for r in _rules if r.county_slug == county]
    return [
        {
            "county": r.county,
            "county_slug": r.county_slug,
            "source_url": r.source_url,
            "rule_number": r.rule_number,
            "title": r.title,
            "content": r.content,
        }
        for r in candidates
    ]


@app.get("/api/counties")
def counties():
    """List available counties."""
    seen: dict[str, str] = {}
    for r in _rules:
        seen[r.county_slug] = r.county
    return [{"slug": slug, "name": name} for slug, name in sorted(seen.items())]


@app.post("/api/reload")
def reload():
    """Reload data from disk (useful after running the scraper)."""
    _load_data()
    return {"loaded": len(_rules)}
