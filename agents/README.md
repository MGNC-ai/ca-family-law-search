# CA Family Law Search — Agents

Each agent maps to one step in the data pipeline. Launch them individually
or chain them as the project grows to more counties.

## Prerequisites

```bash
pip install claude-agent-sdk
export ANTHROPIC_API_KEY=sk-ant-...
```

---

## Workflow steps → agents

| Step | What we did manually | Agent |
|------|----------------------|-------|
| 1 | Created project structure | *(one-time, already done)* |
| 2 | Web-searched for current court URLs | `url_discovery.py` |
| 3 | Ran the scraper | `scraper.py` |
| 4 | Inspected JSON output quality | `data_qa.py` |
| 5 | Fixed stale URLs, re-ran scraper | `url_discovery.py` → edit scraper → `scraper.py` |
| 6 | Added a brand-new county end-to-end | `add_county.py` |

---

## Agents

### `url_discovery.py` — Find current court URLs

Searches the web for working URLs for one or more counties.
Saves results to `agents/discovered_urls.json`.

```bash
# Discover URLs for specific counties
python agents/url_discovery.py "Riverside County"
python agents/url_discovery.py "Orange County" "Alameda County"

# Re-discover all counties already in data/
python agents/url_discovery.py all
```

**Tools used:** `WebSearch`, `WebFetch`

---

### `scraper.py` — Run the scraper

Runs `scrapers/scrape_counties.py` for one or more counties and
summarizes what was extracted.

```bash
python agents/scraper.py               # all counties
python agents/scraper.py la
python agents/scraper.py san_joaquin santa_clara
```

**Tools used:** `Bash`, `Read`, `Glob`

---

### `data_qa.py` — Validate scraped data

Reads all JSON files in `data/` and produces a quality report:
rule counts, empty entries, duplicates, sample content.

```bash
python agents/data_qa.py              # all counties
python agents/data_qa.py la_county   # single file
```

**Tools used:** `Read`, `Glob`

---

### `add_county.py` — Add a new county end-to-end

Full pipeline for onboarding a county not yet in the tool:
1. Discovers URLs via web search
2. Adds a `scrape_<slug>()` function to `scrapers/scrape_counties.py`
3. Creates a placeholder JSON in `data/`
4. Runs the scraper
5. Reports quality

```bash
python agents/add_county.py "Riverside County"
python agents/add_county.py "Orange County"
python agents/add_county.py "Alameda County"
```

**Tools used:** `WebSearch`, `WebFetch`, `Read`, `Edit`, `Write`, `Bash`

---

## Typical workflows

### Re-scrape everything after court sites update

```bash
python agents/url_discovery.py all
# Review agents/discovered_urls.json, update scraper if needed
python agents/scraper.py
python agents/data_qa.py
```

### Add five new counties

```bash
for county in "Riverside County" "Orange County" "Alameda County" \
              "Sacramento County" "San Diego County"; do
  python agents/add_county.py "$county"
done
```

### Investigate a specific county's data quality

```bash
python agents/data_qa.py riverside_county
```
