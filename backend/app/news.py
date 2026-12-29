"""Read the RSS feeds and keep the result in memory for a few minutes."""

import calendar
import logging
import re
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import feedparser

from .apis import SERVICES, fetch_service
from .pictures import from_entry

FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
    "DW": "https://rss.dw.com/rdf/rss-en-all",
    "France 24": "https://www.france24.com/en/rss",
    "NPR": "https://feeds.npr.org/1004/rss.xml",
    "UN News": "https://news.un.org/feed/subscribe/en/news/all/rss.xml",
    "The Hindu": "https://www.thehindu.com/news/international/feeder/default.rss",
}
CACHE_SECONDS = 300

logger = logging.getLogger(__name__)
_cache: tuple[float, list[dict]] | None = None


def parse_feed(source: str, content: bytes) -> list[dict]:
    articles = []
    for entry in feedparser.parse(content).entries:
        title = entry.get("title", "").strip()
        url = entry.get("link", "")
        if not title or not url.startswith(("https://", "http://")):
            continue
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        articles.append(
            {
                "title": title,
                # Tags are removed so that names are not matched inside HTML.
                "summary": re.sub(r"<[^>]+>", " ", entry.get("summary", "")),
                "url": url,
                "source": source,
                "image": from_entry(entry),
                "published": datetime.fromtimestamp(
                    calendar.timegm(published), timezone.utc
                ).isoformat()
                if published
                else None,
            }
        )
    return articles


def _fetch(source: str, url: str) -> list[dict] | None:
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "orbivect/0.1"})
        with urllib.request.urlopen(request, timeout=10) as response:
            return parse_feed(source, response.read())
    except Exception:  # one broken feed must not take down the others
        logger.exception("Could not read the %s feed", source)
        return None


_lock = threading.Lock()


def get_articles() -> list[dict] | None:
    """Nobody waits for the feeds once there is a copy: an old copy is given
    at once, and a new one is fetched in the background."""
    cached = _cache
    if cached is None:
        with _lock:  # the first time, the others wait for the one that fetches
            return _get_articles()
    if time.monotonic() - cached[0] >= CACHE_SECONDS and _lock.acquire(blocking=False):
        threading.Thread(target=_refresh, daemon=True).start()
    return cached[1]


def _refresh() -> None:
    """Fetch again, then free the lock taken by get_articles."""
    try:
        _get_articles()
    except Exception:  # keep the old copy and try next time
        logger.exception("Could not refresh the feeds")
    finally:
        _lock.release()


def _get_articles() -> list[dict] | None:
    """All articles, newest first, or None if every feed failed."""
    global _cache
    if _cache and time.monotonic() - _cache[0] < CACHE_SECONDS:
        return _cache[1]

    with ThreadPoolExecutor() as pool:
        results = list(pool.map(_fetch, FEEDS.keys(), FEEDS.values()))
        extra = list(pool.map(fetch_service, SERVICES))

    if all(result is None for result in results) and not any(extra):
        return _cache[1] if _cache else None

    articles = [article for result in results + extra if result for article in result]
    # The same link can appear twice; keep one.
    articles = list({article["url"]: article for article in articles}.values())
    articles.sort(key=lambda article: article["published"] or "", reverse=True)
    _cache = (time.monotonic(), articles)
    return articles
