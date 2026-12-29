"""News services that need an API key. A service without a key is skipped."""

import json
import logging
import os
import time
import urllib.request
from datetime import datetime, timezone

from .pictures import web_address

# Free plans allow about 100-200 requests a day, so ask only every 30 minutes.
CACHE_SECONDS = 1800

# name: (environment variable, header that carries the key, URL, list in the reply)
# Keys go in headers, never in URLs, so that they do not end up in logs.
SERVICES = {
    "NewsData.io": (
        "NEWSDATA_API_KEY",
        "X-ACCESS-KEY",
        "https://newsdata.io/api/1/latest?language=en&category=world",
        "results",
    ),
    "GNews": (
        "GNEWS_API_KEY",
        "X-Api-Key",
        "https://gnews.io/api/v4/top-headlines?category=world&lang=en&max=10",
        "articles",
    ),
    "NewsAPI": (
        "NEWSAPI_API_KEY",
        "X-Api-Key",
        "https://newsapi.org/v2/top-headlines?language=en&pageSize=100",
        "articles",
    ),
    "Currents": (
        "CURRENTS_API_KEY",
        "Authorization",
        "https://api.currentsapi.services/v1/latest-news?language=en&category=world",
        "news",
    ),
}

logger = logging.getLogger(__name__)
_cache: dict[str, tuple[float, list[dict]]] = {}


def _date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace(" +0000", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def parse_items(service: str, items: list[dict]) -> list[dict]:
    """Turn any service's reply into the same shape as the RSS articles."""
    articles = []
    for item in items:
        title = (item.get("title") or "").strip()
        url = item.get("url") or item.get("link") or ""
        if not title or not url.startswith(("https://", "http://")):
            continue
        source = item.get("source_name") or (item.get("source") or {}).get("name")
        articles.append(
            {
                "title": title,
                "summary": item.get("description") or "",
                "url": url,
                "source": source or service,
                "image": web_address(
                    item.get("image_url") or item.get("urlToImage") or item.get("image")
                ),
                "published": _date(
                    item.get("publishedAt")
                    or item.get("pubDate")
                    or item.get("published")
                ),
            }
        )
    return articles


def fetch_service(service: str) -> list[dict]:
    variable, header, url, field = SERVICES[service]
    key = os.environ.get(variable, "").strip()
    if not key:
        return []

    fetched_at, articles = _cache.get(service, (None, []))
    if fetched_at is not None and time.monotonic() - fetched_at < CACHE_SECONDS:
        return articles

    try:
        request = urllib.request.Request(
            url, headers={header: key, "User-Agent": "orbivect/0.1"}
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            articles = parse_items(service, json.load(response)[field])
        logger.warning("%s returned %d articles", service, len(articles))
    except Exception as error:  # one broken service must not stop the others
        logger.warning("Could not read %s: %s", service, error)
    # A failure is cached too, so that it does not use up the daily limit.
    _cache[service] = (time.monotonic(), articles)
    return articles
