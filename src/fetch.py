"""Monthly paper counts from arXiv and OpenAlex.

For each topic and month, two numbers are saved:
  papers        papers matching the topic's phrases
  total_papers  all papers in the same scope that month (the denominator)

The share is computed later, in analysis.py, so it can change without
re-downloading.

Politeness and resilience:
  - arXiv asks for one request every 3 seconds (https://info.arxiv.org/help/api/tou.html)
  - every answer is cached on disk (data/cache/), so interrupted or repeated
    runs pick up where they stopped
  - failed requests are retried with growing waits
"""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "cache"


# --------------------------------------------------------------------------- #
# Cache and polite HTTP
# --------------------------------------------------------------------------- #

class CountCache:
    """One small JSON file per query, holding the count it returned."""

    def __init__(self, namespace: str, directory: Path = CACHE_DIR):
        self.dir = Path(directory) / namespace
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.dir / (hashlib.sha1(key.encode()).hexdigest() + ".json")

    def get_or_fetch(self, key: str, fetch: Callable[[], int]) -> int:
        p = self._path(key)
        if p.exists():
            return json.loads(p.read_text())["count"]
        count = fetch()
        p.write_text(json.dumps({"key": key, "count": count}))
        return count


class PoliteSession:
    """requests.Session with a minimum gap between calls and retries."""

    def __init__(self, min_interval_s: float, user_agent: str, max_retries: int = 8, timeout_s: float = 60,
                 base_backoff_s: Optional[float] = None, max_backoff_s: float = 120):
        self.min_interval_s, self.max_retries, self.timeout_s = min_interval_s, max_retries, timeout_s
        self.base_backoff_s = base_backoff_s if base_backoff_s is not None else max(min_interval_s, 1.0)
        self.max_backoff_s = max_backoff_s
        self._last = 0.0
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent

    def get(self, url: str, params: Optional[dict] = None) -> requests.Response:
        last = "no response"
        for attempt in range(self.max_retries):
            wait = self.min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            retry_after = None
            try:
                r = self.session.get(url, params=params, timeout=self.timeout_s)
                if r.status_code == 200:
                    return r
                if r.status_code not in (429, 500, 502, 503, 504):
                    r.raise_for_status()
                last = f"HTTP {r.status_code}"
                retry_after = r.headers.get("Retry-After")
            except requests.HTTPError:
                raise
            except requests.RequestException as e:
                last = type(e).__name__
            if attempt == self.max_retries - 1:
                break
            # Exponential backoff (指数退避), capped; honour the server's Retry-After if it gives one.
            pause = min(2 ** attempt * self.base_backoff_s, self.max_backoff_s)
            if retry_after and retry_after.isdigit():
                if float(retry_after) > self.max_backoff_s:
                    # e.g. a daily quota (每日配额) used up: fail now instead of sleeping for hours.
                    raise RuntimeError(f"{url} says retry after {int(retry_after)} s "
                                       f"(~{int(retry_after) / 3600:.1f} h); likely a daily limit. "
                                       "Finished counts are cached; rerun later to resume.")
                pause = max(pause, float(retry_after))
            print(f"\n  {last}, retry {attempt + 1}/{self.max_retries - 1} in {pause:.0f}s", file=sys.stderr, flush=True)
            time.sleep(pause)
        raise RuntimeError(f"Giving up on {url} after {self.max_retries} attempts (last: {last}). "
                           "Finished counts are cached; rerun the same command to resume.")


# --------------------------------------------------------------------------- #
# arXiv
# --------------------------------------------------------------------------- #

ARXIV_API = "https://export.arxiv.org/api/query"
_TOTAL_RE = re.compile(r"<opensearch:totalResults[^>]*>(\d+)</opensearch:totalResults>")


def arxiv_query(month: pd.Period, phrases: Optional[List[str]] = None, cats: Optional[List[str]] = None) -> str:
    """Build an arXiv search: phrases in title or abstract, within categories, within the month."""
    clauses = []
    if phrases:
        parts = []
        for p in phrases:
            q = p.replace('"', "")
            parts += [f'ti:"{q}"', f'abs:"{q}"']
        clauses.append("(" + " OR ".join(parts) + ")")
    if cats:
        clauses.append("(" + " OR ".join(f"cat:{c}" for c in cats) + ")")
    start = month.start_time.strftime("%Y%m%d") + "0000"
    end = month.end_time.strftime("%Y%m%d") + "2359"
    clauses.append(f"submittedDate:[{start} TO {end}]")
    return " AND ".join(clauses)


def parse_arxiv_total(xml_text: str) -> int:
    m = _TOTAL_RE.search(xml_text)
    if not m:
        raise ValueError("No totalResults in arXiv response")
    return int(m.group(1))


class ArxivCounter:
    source = "arxiv"

    def __init__(self, cache: Optional[CountCache] = None, session: Optional[PoliteSession] = None):
        self.cache = cache or CountCache("arxiv")
        # arXiv asks for at most 1 request per 3 s; at exactly 3 s we got HTTP 429 blocks, so keep a margin.
        # When blocked, back off 30 s, 60 s, ... up to 10 min (about 35 min of patience in total).
        self.session = session or PoliteSession(5.0, "trend_tracker (academic research script)",
                                                base_backoff_s=30, max_backoff_s=600)

    def _count(self, query: str) -> int:
        def fetch():
            # max_results=0 returns HTTP 500 (seen Dec 2026), so ask for 1; we only read totalResults.
            r = self.session.get(ARXIV_API, params={"search_query": query, "start": 0, "max_results": 1})
            return parse_arxiv_total(r.text)
        return self.cache.get_or_fetch(query, fetch)

    def month_counts(self, topic: Dict, month: pd.Period):
        cats = topic.get("arxiv_cats")
        return (self._count(arxiv_query(month, topic["phrases"], cats)),
                self._count(arxiv_query(month, None, cats)))


# --------------------------------------------------------------------------- #
# OpenAlex
# --------------------------------------------------------------------------- #

OPENALEX_API = "https://api.openalex.org/works"


def openalex_filter(month: pd.Period, phrases: Optional[List[str]] = None) -> str:
    """Filter string: phrases (boolean OR) in title/abstract, published within the month.

    Commas separate filters in OpenAlex, so they are removed from phrases.
    """
    parts = []
    if phrases:
        expr = " OR ".join('"' + p.replace(",", " ").replace('"', "") + '"' for p in phrases)
        parts.append(f"title_and_abstract.search:{expr}")
    parts.append(f"from_publication_date:{month.start_time:%Y-%m-%d}")
    parts.append(f"to_publication_date:{month.end_time:%Y-%m-%d}")
    return ",".join(parts)


class OpenAlexCounter:
    """OpenAlex covers journals too (useful for AI for science).

    Authentication: set the OPENALEX_API_KEY environment variable (free key at
    https://openalex.org/settings/api). An email (--email) is also sent if given.
    Note: works known only by year are dated January 1, causing January spikes;
    prefer quarterly results for this source.
    """
    source = "openalex"

    def __init__(self, email: Optional[str] = None, api_key: Optional[str] = None,
                 cache: Optional[CountCache] = None, session: Optional[PoliteSession] = None):
        self.email = email
        self.api_key = api_key if api_key is not None else os.environ.get("OPENALEX_API_KEY")
        self.cache = cache or CountCache("openalex")
        self.session = session or PoliteSession(0.15, f"trend_tracker (mailto:{email or 'unknown'})")

    def _count(self, filt: str) -> int:
        def fetch():
            params = {"filter": filt, "per-page": 1, "select": "id"}
            if self.email:
                params["mailto"] = self.email
            if self.api_key:
                params["api_key"] = self.api_key
            return int(self.session.get(OPENALEX_API, params=params).json()["meta"]["count"])
        return self.cache.get_or_fetch(filt, fetch)

    def month_counts(self, topic: Dict, month: pd.Period):
        return self._count(openalex_filter(month, topic["phrases"])), self._count(openalex_filter(month))


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #

def fetch_counts(counter, topics: Dict[str, Dict], months: List[pd.Period], progress=None) -> pd.DataFrame:
    """Counts for every topic and month, as a long table."""
    rows, done, total = [], 0, len(topics) * len(months)
    for key, topic in topics.items():
        for m in months:
            n, tot = counter.month_counts(topic, m)
            rows.append({"month": str(m), "topic": key, "source": counter.source,
                         "papers": n, "total_papers": tot})
            done += 1
            if progress:
                progress(done, total, key, m)
    return pd.DataFrame(rows)
