"""
Scraper for California county family law local rules.
Targets: Los Angeles, San Joaquin, Santa Clara.

Outputs one JSON file per county into ../data/.

Dependencies:
    pip install requests beautifulsoup4 pypdf
"""

import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

try:
    from pypdf import PdfReader
    import io
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("pypdf not installed — PDF extraction disabled. Run: pip install pypdf")

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; CA-FamilyLaw-Research-Bot/1.0; "
        "+https://github.com/example/ca-family-law-search)"
    )
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fetch_html(url: str, timeout: int = 20, verify: bool = True) -> Optional[BeautifulSoup]:
    """Fetch a URL and return a BeautifulSoup object, or None on failure."""
    try:
        resp = SESSION.get(url, timeout=timeout, verify=verify)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as exc:
        print(f"  [WARN] Could not fetch {url}: {exc}")
        return None


def fetch_pdf_text(url: str, timeout: int = 30, verify: bool = True) -> Optional[str]:
    """Download a PDF and extract its text, or return None."""
    if not PDF_SUPPORT:
        return None
    try:
        resp = SESSION.get(url, timeout=timeout, verify=verify)
        resp.raise_for_status()
        reader = PdfReader(io.BytesIO(resp.content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    except Exception as exc:
        print(f"  [WARN] Could not extract PDF {url}: {exc}")
        return None


def clean(text: str) -> str:
    """Collapse whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def find_pdf_links(soup: BeautifulSoup, base_url: str, keyword: str = "rule") -> list[str]:
    """Return absolute URLs of PDF links whose anchor text matches a keyword."""
    links = []
    for a in soup.find_all("a", href=True):
        href: str = a["href"]
        text = a.get_text(strip=True).lower()
        if href.lower().endswith(".pdf") and keyword.lower() in text:
            if href.startswith("http"):
                links.append(href)
            elif href.startswith("/"):
                from urllib.parse import urlparse
                parsed = urlparse(base_url)
                links.append(f"{parsed.scheme}://{parsed.netloc}{href}")
            else:
                links.append(base_url.rstrip("/") + "/" + href)
    return links


def _is_toc_entry(title: str, content: str) -> bool:
    """Return True if this rule looks like a table-of-contents entry rather than real content.

    TOC entries have titles or content with leader dots (......) followed by
    a page number, or content that is purely page numbers/whitespace.
    """
    # Title or content contains a run of 4+ dots — classic PDF TOC leader
    if re.search(r'\.{4,}', title):
        return True
    if re.search(r'\.{4,}', content):
        return True
    # Content is very short and consists almost entirely of digits and whitespace
    if content and len(content) < 80:
        non_digit = re.sub(r'[\d\s.,()\-]', '', content)
        if len(non_digit) < 5:
            return True
    return False


def split_pdf_into_rules(raw_text: str) -> list[dict]:
    """
    Heuristic: split PDF text on lines that look like rule numbers
    (e.g. 'Rule 5.1', '7.100', 'RULE 3').
    Returns a list of {rule_number, title, content} dicts.
    TOC entries (leader-dot titles, page-number-only content) are skipped.
    """
    rule_pattern = re.compile(
        r"^(Rule\s+\d[\d.]*|\d{1,2}\.\d{1,4})\s*[.\-–]?\s*(.*)$",
        re.IGNORECASE | re.MULTILINE,
    )
    matches = list(rule_pattern.finditer(raw_text))
    if not matches:
        # No structure found — return the whole blob as a single entry
        return [{"rule_number": "", "title": "Full text", "content": clean(raw_text)}]

    raw_rules = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)
        title = clean(m.group(2))
        content = clean(raw_text[start:end])
        if _is_toc_entry(title, content):
            continue
        raw_rules.append({
            "rule_number": m.group(1).strip(),
            "title": title,
            "content": content,
        })

    # Deduplicate by rule_number: keep the entry with the longest content
    # (in-text references to a rule produce short spurious matches)
    seen: dict[str, dict] = {}
    for rule in raw_rules:
        rn = rule["rule_number"]
        if not rn or rn not in seen or len(rule["content"]) > len(seen[rn]["content"]):
            seen[rn] = rule
    return list(seen.values())


def save(county_slug: str, county_name: str, source_url: str, rules: list[dict]) -> None:
    out = {
        "county": county_name,
        "last_scraped": date.today().isoformat(),
        "source_url": source_url,
        "rule_count": len(rules),
        "rules": rules,
    }
    path = DATA_DIR / f"{county_slug}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"  Saved {len(rules)} rules → {path}")


# ---------------------------------------------------------------------------
# County scrapers
# ---------------------------------------------------------------------------

def scrape_los_angeles() -> None:
    """
    LA Superior Court family law local rules.
    Index: https://www.lacourt.ca.gov/pages/cp/gi-court-rules
    Chapter 5 (Family Law) PDF: https://www.lacourt.ca.gov/courtrules/CurrentCourtRulesPDF/Chap5.pdf
    """
    print("\n=== Los Angeles County ===")
    BASE = "https://www.lacourt.ca.gov"
    INDEX_URL = f"{BASE}/pages/cp/gi-court-rules"
    # Known direct PDF for family law chapter — used as fallback if discovery fails
    FAMILY_PDF = f"{BASE}/courtrules/CurrentCourtRulesPDF/Chap5.pdf"

    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []

    if soup:
        # Discover all PDFs on the rules index page
        pdf_links = [
            href if href.startswith("http") else f"{BASE}{href}"
            for a in soup.find_all("a", href=True)
            if (href := a["href"]).lower().endswith(".pdf")
        ]
        # Prefer chapter 5 / family links; fall back to any PDF found
        family_links = [u for u in pdf_links if "chap5" in u.lower() or "family" in u.lower()]
        targets = family_links or pdf_links or [FAMILY_PDF]
        print(f"  Found {len(pdf_links)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        # Discovery failed — go straight to the known PDF
        targets = [FAMILY_PDF]
        print(f"  Index fetch failed; trying known PDF directly")

    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)

    if not rules:
        print("  No rules extracted — storing index page content.")
        if soup:
            body = soup.get_text(separator="\n")
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(body)}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]

    save("la_county", "Los Angeles", INDEX_URL, rules)


def scrape_san_joaquin() -> None:
    """
    San Joaquin Superior Court local rules.
    Index: https://www.sjcourts.org/general-info/local-rules/
    Known PDF: https://www.sjcourts.org/wp-content/uploads/2023/12/Local-Rules-eff.-1-1-2024.pdf
    """
    print("\n=== San Joaquin County ===")
    BASE = "https://www.sjcourts.org"
    INDEX_URL = f"{BASE}/general-info/local-rules/"
    # Try newest rule versions first; fall back to older known-good URLs
    KNOWN_PDFS = [
        f"{BASE}/wp-content/uploads/2024/12/Local-Rules-eff-1-1-2025.pdf",
        f"{BASE}/wp-content/uploads/2023/12/Local-Rules-eff.-1-1-2024.pdf",
    ]

    # URLs to skip — not local rules (bail schedules, proposed changes, etc.)
    SKIP_KEYWORDS = ("bail", "proposed", "fee", "schedule", "compliant")

    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []

    if soup:
        all_pdfs = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if not href.lower().endswith(".pdf"):
                continue
            full = href if href.startswith("http") else f"{BASE}{href}"
            lower = full.lower()
            if any(kw in lower for kw in SKIP_KEYWORDS):
                continue
            all_pdfs.append(full)

        # Prefer the most recent "local-rules" PDF — sort descending, take one
        local_rule_pdfs = sorted(
            [u for u in all_pdfs if "local-rule" in u.lower()],
            reverse=True
        )
        targets = local_rule_pdfs[:1] or all_pdfs[:1] or KNOWN_PDFS[:1]
        print(f"  Found {len(all_pdfs)} eligible PDF(s); using: {targets[0] if targets else 'none'}")
    else:
        targets = KNOWN_PDFS[:1]
        print(f"  Index fetch failed; trying known PDF directly")

    for url in targets:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)

    if not rules:
        print("  Falling back to page text.")
        if soup:
            body = soup.get_text(separator="\n")
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(body)}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]

    save("san_joaquin_county", "San Joaquin", INDEX_URL, rules)


def scrape_santa_clara() -> None:
    """
    Santa Clara Superior Court family law local rules.
    Index: https://santaclara.courts.ca.gov/general-information/local-rules-court
    Family PDF: https://santaclara.courts.ca.gov/system/files/rules/family.pdf
    """
    print("\n=== Santa Clara County ===")
    BASE = "https://santaclara.courts.ca.gov"
    INDEX_URL = f"{BASE}/general-information/local-rules-court"
    FAMILY_PDF = f"{BASE}/system/files/rules/family.pdf"

    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []

    if soup:
        all_pdfs = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.lower().endswith(".pdf"):
                full = href if href.startswith("http") else f"{BASE}{href}"
                all_pdfs.append(full)

        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print(f"  Index fetch failed; trying known family PDF directly")

    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)

    if not rules:
        print("  Falling back to page text.")
        if soup:
            body = soup.get_text(separator="\n")
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(body)}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]

    save("santa_clara_county", "Santa Clara", INDEX_URL, rules)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def scrape_san_diego_county() -> None:
    """
    San Diego County Superior Court family law local rules.
    Index: https://www.sdcourt.ca.gov/sdcourt/familyandchildren2/familylawrules
    Family PDF: https://www.sdcourt.ca.gov/sites/default/files/sdcourt/generalinformation/localrulesofcourt/division_v_-_family_law__2026.pdf
    """
    print("\n=== San Diego County ===")
    BASE = "https://www.sdcourt.ca.gov"
    INDEX_URL = f"{BASE}/sdcourt/familyandchildren2/familylawrules"
    FAMILY_PDF = "https://www.sdcourt.ca.gov/sites/default/files/sdcourt/generalinformation/localrulesofcourt/division_v_-_family_law__2026.pdf"

    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []

    if soup:
        all_pdfs = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.lower().endswith(".pdf"):
                full = href if href.startswith("http") else f"{BASE}{href}"
                all_pdfs.append(full)

        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print(f"  Index fetch failed; trying known family PDF directly")

    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)

    if not rules:
        print("  Falling back to page text.")
        if soup:
            body = soup.get_text(separator="\n")
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(body)}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]

    save("san_diego_county", "San Diego County", INDEX_URL, rules)

def scrape_orange_county() -> None:
    """
    Orange County Superior Court family law local rules.
    Index: https://www.occourts.org/forms-filing/rules-court
    Family PDF (Division 7): https://www.occourts.org/system/files/local-rules/div7.pdf
    """
    print("\n=== Orange County ===")
    BASE = "https://www.occourts.org"
    INDEX_URL = f"{BASE}/forms-filing/rules-court"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/div7.pdf"
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "div7" in u.lower() or "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known family PDF directly")
    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("orange_county", "Orange", INDEX_URL, rules)


def scrape_riverside_county() -> None:
    """
    Riverside County Superior Court family law local rules.
    Index: https://www.riverside.courts.ca.gov/general-information/local-rules
    """
    print("\n=== Riverside County ===")
    BASE = "https://www.riverside.courts.ca.gov"
    INDEX_URL = f"{BASE}/general-information/local-rules"
    FAMILY_PDF = f"{BASE}/system/files/title5.pdf"
    soup = fetch_html(INDEX_URL, verify=False)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}/{href.lstrip('/')}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "title5" in u.lower()]
        targets = family_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url, verify=False)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("riverside_county", "Riverside", INDEX_URL, rules)


def scrape_sacramento_county() -> None:
    """
    Sacramento County Superior Court family law local rules.
    Index: https://www.saccourt.ca.gov/local-rules/local-rules.aspx
    Family PDF (Chapter 9): https://www.saccourt.ca.gov/local-rules/docs/local-rules.pdf
    Note: Goes directly to known PDF; skips index discovery to avoid non-family chapters.
    """
    print("\n=== Sacramento County ===")
    BASE = "https://www.saccourt.ca.gov"
    INDEX_URL = f"{BASE}/local-rules/local-rules.aspx"
    # Chapter 9 covers family law in Sacramento's local rules
    FAMILY_PDF = f"{BASE}/local-rules/docs/chapter9.pdf"
    FALLBACK_PDF = f"{BASE}/local-rules/docs/local-rules.pdf"
    print(f"  Extracting family law chapter: {FAMILY_PDF}")
    rules: list[dict] = []
    text = fetch_pdf_text(FAMILY_PDF)
    if not text:
        print(f"  Chapter 9 not found; falling back to full rules PDF")
        text = fetch_pdf_text(FALLBACK_PDF)
    if text:
        all_rules = split_pdf_into_rules(text)
        # Filter to rules that look like family law (rule numbers 9.x or containing family keywords)
        family_keywords = ["family", "dissolution", "custody", "visitation", "support", "parentage", "domestic"]
        rules = [r for r in all_rules if
                 re.match(r'^\d*\.?\d*9\.\d', r.get("rule_number", "")) or
                 any(kw in (r.get("title","") + r.get("content","")).lower() for kw in family_keywords)]
        if not rules:
            rules = all_rules  # fallback: use all if filter yields nothing
        print(f"  Extracted {len(rules)} family law rules")
    if not rules:
        print("  Falling back to page text.")
        soup = fetch_html(INDEX_URL)
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("sacramento_county", "Sacramento", INDEX_URL, rules)


def scrape_alameda_county() -> None:
    """
    Alameda County Superior Court family law local rules.
    Index: https://www.alameda.courts.ca.gov/general-information/local-rules-forms
    Family PDF (Title 5 English): pattern 05-title-5-YYYYMMDD.pdf (no language suffix)
    Note: Excludes Spanish (_sp), Chinese simplified (_chs), and traditional (_cht) translations.
    """
    print("\n=== Alameda County ===")
    BASE = "https://www.alameda.courts.ca.gov"
    INDEX_URL = f"{BASE}/general-information/local-rules-forms"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/05-title-5-20260101.pdf"
    TRANSLATION_SUFFIXES = ("_sp.pdf", "_chs.pdf", "_cht.pdf", "_mam.pdf")
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        # Title 5 English only: contains "title-5" and does NOT end with a translation suffix
        family_pdfs = [u for u in all_pdfs
                       if "title-5" in u.lower()
                       and not any(u.lower().endswith(s) for s in TRANSLATION_SUFFIXES)]
        targets = family_pdfs[:1] or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} English Title 5 target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known family PDF directly")
    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("alameda_county", "Alameda", INDEX_URL, rules)


def scrape_san_bernardino_county() -> None:
    """
    San Bernardino County Superior Court family law local rules.
    Index: https://sanbernardino.courts.ca.gov/forms-filing/local-rules-court
    PDF: https://sanbernardino.courts.ca.gov/system/files/local-rules/rulesofcourt.pdf
    Note: Full rules PDF is filtered to Division 15 (family law, RULE 15xx) and
    rules containing family law keywords.
    """
    print("\n=== San Bernardino County ===")
    BASE = "https://sanbernardino.courts.ca.gov"
    INDEX_URL = f"{BASE}/forms-filing/local-rules-court"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/rulesofcourt.pdf"
    FAMILY_KEYWORDS = ["family", "dissolution", "custody", "visitation", "support",
                       "parentage", "domestic", "marital", "divorce", "restraining"]
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:2]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            all_rules = split_pdf_into_rules(text)
            # Keep Division 15 rules (15xx) or rules containing family law keywords
            filtered = [r for r in all_rules if
                        re.match(r'^(RULE\s+)?15\d{2}', r.get("rule_number", ""), re.IGNORECASE) or
                        any(kw in (r.get("title","") + r.get("content","")).lower() for kw in FAMILY_KEYWORDS)]
            rules.extend(filtered or all_rules[:50])
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("san_bernardino_county", "San Bernardino", INDEX_URL, rules)


def scrape_san_francisco_county() -> None:
    """
    San Francisco County Superior Court family law local rules.
    Index: https://sf.courts.ca.gov/general-information/san-francisco-local-rules-court
    """
    print("\n=== San Francisco County ===")
    BASE = "https://sf.courts.ca.gov"
    INDEX_URL = f"{BASE}/general-information/san-francisco-local-rules-court"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/final-courts-proposed-changes-lrsf-effective-january-1-2025.pdf"
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:5]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            rules.extend(split_pdf_into_rules(text))
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("san_francisco_county", "San Francisco", INDEX_URL, rules)


def scrape_fresno_county() -> None:
    """
    Fresno County Superior Court family law local rules.
    Index: https://www.fresno.courts.ca.gov/forms-filing/local-rules
    PDF: https://www.fresno.courts.ca.gov/system/files/local-rules/july-2025-master-printing-document.pdf
    """
    print("\n=== Fresno County ===")
    BASE = "https://www.fresno.courts.ca.gov"
    INDEX_URL = f"{BASE}/forms-filing/local-rules"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/july-2025-master-printing-document.pdf"
    FAMILY_KEYWORDS = ["family", "dissolution", "custody", "visitation", "support",
                       "parentage", "domestic", "marital", "divorce", "restraining"]
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:2]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            all_rules = split_pdf_into_rules(text)
            filtered = [r for r in all_rules if
                        any(kw in (r.get("title", "") + r.get("content", "")).lower() for kw in FAMILY_KEYWORDS)]
            rules.extend(filtered or all_rules[:50])
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("fresno_county", "Fresno", INDEX_URL, rules)


def scrape_ventura_county() -> None:
    """
    Ventura County Superior Court family law local rules.
    Index: https://ventura.courts.ca.gov/forms-filing/local-rules-court
    """
    print("\n=== Ventura County ===")
    BASE = "https://ventura.courts.ca.gov"
    INDEX_URL = f"{BASE}/forms-filing/local-rules-court"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/local-rules-2025.pdf"
    FAMILY_KEYWORDS = ["family", "dissolution", "custody", "visitation", "support",
                       "parentage", "domestic", "marital", "divorce", "restraining"]
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:2]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            all_rules = split_pdf_into_rules(text)
            filtered = [r for r in all_rules if
                        any(kw in (r.get("title", "") + r.get("content", "")).lower() for kw in FAMILY_KEYWORDS)]
            rules.extend(filtered or all_rules[:50])
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("ventura_county", "Ventura", INDEX_URL, rules)


def scrape_contra_costa_county() -> None:
    """
    Contra Costa County Superior Court family law local rules.
    Index: https://www.cc-courts.org/general/local-rules.aspx
    PDF: https://contracosta.courts.ca.gov/system/files/general/july2025localrules-final.pdf
    """
    print("\n=== Contra Costa County ===")
    BASE = "https://www.cc-courts.org"
    INDEX_URL = f"{BASE}/general/local-rules.aspx"
    FAMILY_PDF = "https://contracosta.courts.ca.gov/system/files/general/july2025localrules-final.pdf"
    FAMILY_KEYWORDS = ["family", "dissolution", "custody", "visitation", "support",
                       "parentage", "domestic", "marital", "divorce", "restraining"]
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        family_pdfs = [u for u in all_pdfs if "family" in u.lower()]
        targets = family_pdfs or all_pdfs or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known PDF directly")
    for url in targets[:2]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            all_rules = split_pdf_into_rules(text)
            filtered = [r for r in all_rules if
                        any(kw in (r.get("title", "") + r.get("content", "")).lower() for kw in FAMILY_KEYWORDS)]
            rules.extend(filtered or all_rules[:50])
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("contra_costa_county", "Contra Costa", INDEX_URL, rules)


def scrape_san_mateo_county() -> None:
    """
    San Mateo County Superior Court family law local rules.
    Index: https://sanmateo.courts.ca.gov/general-information/local-rules
    Family PDF (Section 5): https://sanmateo.courts.ca.gov/system/files/local-rules/section5_localrules.pdf
    """
    print("\n=== San Mateo County ===")
    BASE = "https://sanmateo.courts.ca.gov"
    INDEX_URL = f"{BASE}/general-information/local-rules"
    FAMILY_PDF = f"{BASE}/system/files/local-rules/section5_localrules.pdf"
    FAMILY_KEYWORDS = ["family", "dissolution", "custody", "visitation", "support",
                       "parentage", "domestic", "marital", "divorce", "restraining"]
    soup = fetch_html(INDEX_URL)
    rules: list[dict] = []
    if soup:
        all_pdfs = [href if href.startswith("http") else f"{BASE}{href}"
                    for a in soup.find_all("a", href=True)
                    if (href := a["href"]).lower().endswith(".pdf")]
        # Prefer Section 5 (family law) PDF
        family_pdfs = [u for u in all_pdfs if "section5" in u.lower() or "family" in u.lower()]
        targets = family_pdfs[:1] or [FAMILY_PDF]
        print(f"  Found {len(all_pdfs)} PDF(s) on index; using {len(targets)} Section 5 target(s)")
    else:
        targets = [FAMILY_PDF]
        print("  Index fetch failed; trying known family PDF directly")
    for url in targets[:2]:
        print(f"  Extracting: {url}")
        text = fetch_pdf_text(url)
        if text:
            all_rules = split_pdf_into_rules(text)
            filtered = [r for r in all_rules if
                        any(kw in (r.get("title", "") + r.get("content", "")).lower() for kw in FAMILY_KEYWORDS)]
            rules.extend(filtered or all_rules)
        time.sleep(1)
    if not rules:
        print("  Falling back to page text.")
        if soup:
            rules = [{"rule_number": "", "title": "Index page content", "content": clean(soup.get_text(separator="\n"))}]
        else:
            rules = [{"rule_number": "", "title": "Fetch failed", "content": ""}]
    save("san_mateo_county", "San Mateo", INDEX_URL, rules)


COUNTIES = {
    "la": scrape_los_angeles,
    "san_joaquin": scrape_san_joaquin,
    "santa_clara": scrape_santa_clara,
    "san_diego": scrape_san_diego_county,
    "orange": scrape_orange_county,
    "riverside": scrape_riverside_county,
    "sacramento": scrape_sacramento_county,
    "alameda": scrape_alameda_county,
    "san_bernardino": scrape_san_bernardino_county,
    "san_francisco": scrape_san_francisco_county,
    "fresno": scrape_fresno_county,
    "ventura": scrape_ventura_county,
    "contra_costa": scrape_contra_costa_county,
    "san_mateo": scrape_san_mateo_county,
}

if __name__ == "__main__":
    targets = sys.argv[1:] or list(COUNTIES.keys())
    invalid = [t for t in targets if t not in COUNTIES]
    if invalid:
        print(f"Unknown counties: {invalid}. Valid: {list(COUNTIES.keys())}")
        sys.exit(1)

    for name in targets:
        COUNTIES[name]()

    print("\nDone.")
