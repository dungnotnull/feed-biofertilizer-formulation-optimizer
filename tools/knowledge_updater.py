# -*- coding: utf-8 -*-
"""Self-improving knowledge pipeline for the feed / bio-fertilizer optimizer.

Pipeline
--------
1. Query authoritative APIs: ArXiv Atom, Crossref, and optional web search.
2. Parse title, authors, date, URL/DOI, abstract.
3. Score by recency + keyword relevance.
4. Deduplicate by URL/DOI SHA-1 hash.
5. Append new entries to ``SECOND-KNOWLEDGE-BRAIN.md`` and write a dated log.

The pipeline degrades gracefully: missing ``crawl4ai``/``requests``/network/API
keys are logged but do not corrupt the brain.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence


DEFAULT_BRAIN = Path(__file__).resolve().parent.parent / "SECOND-KNOWLEDGE-BRAIN.md"
DEFAULT_LOG = Path(__file__).resolve().parent / "knowledge_updater.log"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "knowledge_updater_config.json"

ARXIV_CATEGORIES = ["q-bio.QM", "q-bio.PE", "cs.AI", "stat.ML"]
SEARCH_QUERIES = [
    "least cost feed formulation linear programming",
    "bio-fertilizer microbial inoculant carbon nitrogen ratio",
    "precision livestock nutrition",
    "raw material feed price index",
    "ruminant gossypol cottonseed safety limit"
]
DOMAINS = ["fao.org", "feedipedia.org", "ams.usda.gov", "nationalacademies.org"]
KEYWORDS = list({w.lower() for q in SEARCH_QUERIES for w in q.split() if len(w) > 2})


@dataclass
class Entry:
    title: str
    authors: str
    year: str
    venue: str
    url: str
    doi: str
    abstract: str
    relevance: float = 0.0
    hash: str = ""
    source: str = ""


def _hash(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8", "ignore")).hexdigest()[:12]


def _read_brain_hashes(path: Path) -> set:
    if not path.exists():
        return set()
    text = path.read_text(encoding="utf-8", errors="ignore")
    return set(re.findall(r"<!--h:([0-9a-f]{12})-->", text))


def _today() -> str:
    return datetime.date.today().isoformat()


def _score_relevance(entry: Entry) -> float:
    text = (entry.title + " " + entry.abstract).lower()
    kw_hits = sum(1 for k in set(KEYWORDS) if k in text)
    try:
        d = datetime.date.fromisoformat(entry.year) if re.match(r"\d{4}-\d{2}-\d{2}", entry.year) else datetime.date(int(entry.year), 1, 1)
        age_days = (datetime.date.today() - d).days
        recency = max(0.0, 1.0 - age_days / 730.0)
    except Exception:
        recency = 0.0
    return kw_hits + 2.0 * recency


def _parse_atom_entry(block: str) -> Optional[Entry]:
    def tag(t: str) -> str:
        m = re.search(rf"\u003c{t}\u003e(.*?)\u003c/{t}\u003e", block, re.S)
        return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    title = tag("title")
    summary = tag("summary")
    published = tag("published")[:10]
    authors = ", ".join(re.findall(r"\u003cname\u003e(.*?)\u003c/name\u003e", block))
    m_id = re.search(r"\u003cid\u003e(.*?)\u003c/id\u003e", block, re.S)
    url = m_id.group(1).strip() if m_id else ""
    if not title:
        return None
    return Entry(
        title=title, authors=authors[:80], year=published or _today()[:4],
        venue="arXiv", url=url, doi="", abstract=summary[:600],
        source="arXiv Atom API"
    )


def fetch_arxiv(categories: Sequence[str], max_results: int = 15) -> List[Entry]:
    """Query the ArXiv Atom API for recent papers."""
    out: List[Entry] = []
    for cat in categories:
        q = "cat:" + cat
        params = urllib.parse.urlencode({
            "search_query": q,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": max_results
        })
        url = "http://export.arxiv.org/api/query?" + params
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                data = r.read().decode("utf-8", "ignore")
        except Exception as exc:
            logging.warning("arXiv fetch failed for %s: %s", cat, exc)
            continue
        for block in re.findall(r"\u003centry\u003e(.*?)\u003c/entry\u003e", data, re.S):
            entry = _parse_atom_entry(block)
            if entry:
                out.append(entry)
    return out


def fetch_crossref(queries: Sequence[str], rows_per_query: int = 5) -> List[Entry]:
    """Query Crossref for peer-reviewed works matching the search terms."""
    out: List[Entry] = []
    for q in queries:
        params = urllib.parse.urlencode({"query": q, "rows": rows_per_query, "sort": "relevance"})
        url = "https://api.crossref.org/works?" + params
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as exc:
            logging.warning("Crossref fetch failed for %r: %s", q, exc)
            continue
        for item in data.get("message", {}).get("items", []):
            authors = ", ".join(
                f"{a.get('given', '')} {a.get('family', '')}".strip()
                for a in item.get("author", [])[:3]
            )
            url = item.get("URL", "")
            doi = item.get("DOI", "")
            title = item.get("title", [""])[0]
            year = str(item.get("published-print", item.get("published-online", {"date-parts": [[""]]})).get("date-parts", [[""]])[0][0])
            abstract = item.get("abstract", "")[:600]
            venue = item.get("container-title", ["Crossref"])[0]
            if title:
                out.append(Entry(title=title, authors=authors[:80], year=year or _today()[:4],
                                 venue=venue, url=url, doi=doi, abstract=abstract,
                                 source="Crossref API"))
    return out


def fetch_crawl4ai_domains(domains: Sequence[str]) -> List[Entry]:
    """Use crawl4ai to scan authoritative domains if the library is installed."""
    try:
        from crawl4ai import WebCrawler
    except Exception as exc:
        logging.info("crawl4ai not installed; skipping domain crawl: %s", exc)
        return []
    out: List[Entry] = []
    crawler = WebCrawler()
    try:
        crawler.warmup()
    except Exception:
        pass
    for d in domains:
        try:
            res = crawler.run(url="https://" + d)
            md = (res.markdown or "")[:500]
            out.append(Entry(
                title=f"Domain scan: {d}", authors="", venue="Web",
                year=_today(), url=f"https://{d}", doi="",
                abstract=md, source="crawl4ai"
            ))
        except Exception as exc:
            logging.warning("crawl4ai failed for %s: %s", d, exc)
    return out


def fetch_websearch(queries: Sequence[str], api_key: Optional[str] = None) -> List[Entry]:
    """Fetch web-search results via SerpApi when an API key is available."""
    if not api_key:
        return []
    try:
        import requests
    except Exception:
        return []
    out: List[Entry] = []
    for q in queries:
        url = "https://serpapi.com/search"
        try:
            r = requests.get(url, params={"q": q, "api_key": api_key, "engine": "google", "num": 5}, timeout=20)
            r.raise_for_status()
            data = r.json()
            for item in data.get("organic_results", []):
                out.append(Entry(
                    title=item.get("title", "")[:100],
                    authors="",
                    year=_today(),
                    venue="WebSearch",
                    url=item.get("link", ""),
                    doi="",
                    abstract=item.get("snippet", "")[:400],
                    source="SerpApi"
                ))
        except Exception as exc:
            logging.warning("WebSearch failed for %r: %s", q, exc)
    return out


def _append_entries(entries: Sequence[Entry], brain_path: Path, dry_run: bool = False) -> Tuple[int, int]:
    existing = _read_brain_hashes(brain_path)
    deduped: List[Entry] = []
    seen = set(existing)
    for e in entries:
        key = _hash(e.url or e.doi or e.title)
        e.hash = key
        if key in seen:
            continue
        seen.add(key)
        e.relevance = _score_relevance(e)
        deduped.append(e)
    if not deduped:
        return 0, 0

    deduped.sort(key=lambda e: e.relevance, reverse=True)
    lines: List[str] = []
    today = _today()
    for e in deduped:
        row = (f"| {e.title[:90].replace('|', '/')} | {e.authors[:40] or '-'} | "
               f"{e.year[:4] if e.year else '-'} | {e.venue} | "
               f"{e.url or e.doi or '-'} | score={e.relevance:.2f} <!--h:{e.hash}--> |")
        lines.append(row)

    if dry_run:
        return len(deduped), 0

    brain_path.parent.mkdir(parents=True, exist_ok=True)
    with open(brain_path, "a", encoding="utf-8") as f:
        f.write(f"\n\u003c!-- auto-appended {today} --\u003e\n")
        f.write("\n".join(lines) + "\n")
        for e in deduped:
            f.write(f"- {today} — added: {e.title[:90]} from {e.source}\n")
    return len(deduped), len(entries) - len(deduped)


def load_config(path: Path) -> Dict[str, any]:
    if not path.exists():
        return {
            "arxiv_categories": ARXIV_CATEGORIES,
            "search_queries": SEARCH_QUERIES,
            "domains": DOMAINS,
            "max_arxiv_results": 15,
            "crossref_rows": 5
        }
    return json.loads(path.read_text(encoding="utf-8"))


def run(brain_path: Optional[Path] = None, config_path: Optional[Path] = None,
        since: Optional[str] = None, dry_run: bool = False,
        log_path: Optional[Path] = None) -> Dict[str, any]:
    """Run the knowledge updater and return a summary dict."""
    brain = Path(brain_path) if brain_path else DEFAULT_BRAIN
    cfg = load_config(Path(config_path) if config_path else DEFAULT_CONFIG)
    logging.basicConfig(
        filename=str(log_path or DEFAULT_LOG),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    logging.info("Knowledge updater started (dry_run=%s)", dry_run)
    entries: List[Entry] = []
    entries += fetch_arxiv(cfg.get("arxiv_categories", ARXIV_CATEGORIES),
                          cfg.get("max_arxiv_results", 15))
    entries += fetch_crossref(cfg.get("search_queries", SEARCH_QUERIES),
                              cfg.get("crossref_rows", 5))
    entries += fetch_crawl4ai_domains(cfg.get("domains", DOMAINS))
    entries += fetch_websearch(cfg.get("search_queries", SEARCH_QUERIES),
                               api_key=os.environ.get("SERPAPI_KEY"))

    if not entries:
        logging.info("No entries fetched (offline or no matching sources). Brain left unchanged.")
        return {"added": 0, "skipped": 0, "fetched": 0, "brain": str(brain)}

    if since:
        since_date = datetime.date.fromisoformat(since)
        entries = [e for e in entries
                   if _date_or_year(e.year) >= since_date]

    added, skipped = _append_entries(entries, brain, dry_run=dry_run)
    logging.info("Knowledge updater finished: added=%d skipped=%d", added, skipped)
    return {"added": added, "skipped": skipped, "fetched": len(entries), "brain": str(brain)}


def _date_or_year(value: str) -> datetime.date:
    try:
        return datetime.date.fromisoformat(value)
    except Exception:
        return datetime.date(int(value), 1, 1)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Update SECOND-KNOWLEDGE-BRAIN.md")
    parser.add_argument("--brain", type=Path, default=DEFAULT_BRAIN)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--since", type=str, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    args = parser.parse_args(argv)
    summary = run(brain_path=args.brain, config_path=args.config,
                  since=args.since, dry_run=args.dry_run, log_path=args.log)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
