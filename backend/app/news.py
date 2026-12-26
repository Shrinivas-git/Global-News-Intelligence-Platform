"""Read the RSS feeds and keep the result in memory for a few minutes."""

import calendar
import logging
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import feedparser

FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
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
        published = entry.get("published_parsed")
        articles.append(
            {
                "title": title,
                "summary": entry.get("summary", ""),
                "url": url,
                "source": source,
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
        request = urllib.request.Request(url, headers={"User-Agent": "news-tracker/0.1"})
        with urllib.request.urlopen(request, timeout=10) as response:
            return parse_feed(source, response.read())
    except Exception:  # one broken feed must not take down the others
        logger.exception("Could not read the %s feed", source)
        return None


def get_articles() -> list[dict] | None:
    """All articles, newest first, or None if every feed failed."""
    global _cache
    if _cache and time.monotonic() - _cache[0] < CACHE_SECONDS:
        return _cache[1]

    with ThreadPoolExecutor() as pool:
        results = list(pool.map(_fetch, FEEDS.keys(), FEEDS.values()))

    if all(result is None for result in results):
        return _cache[1] if _cache else None

    articles = [article for result in results if result for article in result]
    articles.sort(key=lambda article: article["published"] or "", reverse=True)
    _cache = (time.monotonic(), articles)
    return articles
