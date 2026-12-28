"""Recent earthquakes (USGS) and storms, floods and volcanoes (NASA EONET).

Both are free public feeds that need no key.
"""

import json
import logging
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

QUAKES_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
EVENTS_URL = (
    "https://eonet.gsfc.nasa.gov/api/v3/events"
    "?status=open&days=14&category=severeStorms,volcanoes,floods"
)
CACHE_SECONDS = 600
KINDS = {"severeStorms": "storm", "volcanoes": "volcano", "floods": "flood"}

logger = logging.getLogger(__name__)
# source name: (when it was asked, what it returned)
_cache: dict[str, tuple[float, list[dict]]] = {}


def _link(url: str | None, fallback: str) -> str:
    return url if url and url.startswith("https://") else fallback


def parse_quakes(data: dict) -> list[dict]:
    events = []
    for feature in data.get("features", []):
        try:
            info = feature["properties"]
            longitude, latitude = feature["geometry"]["coordinates"][:2]
            events.append(
                {
                    "kind": "earthquake",
                    "title": info["title"],
                    "latitude": float(latitude),
                    "longitude": float(longitude),
                    "strength": float(info["mag"]),
                    "time": datetime.fromtimestamp(
                        info["time"] / 1000, timezone.utc
                    ).isoformat(),
                    "url": _link(info.get("url"), "https://earthquake.usgs.gov/"),
                }
            )
        except (KeyError, TypeError, ValueError):
            continue  # skip one bad record, keep the rest
    return events


def parse_events(data: dict) -> list[dict]:
    events = []
    for event in data.get("events", []):
        try:
            # The last point is the latest position.
            point = event["geometry"][-1]
            if point["type"] != "Point":
                continue
            longitude, latitude = point["coordinates"][:2]
            sources = event.get("sources") or [{}]
            events.append(
                {
                    "kind": KINDS[event["categories"][0]["id"]],
                    "title": event["title"],
                    "latitude": float(latitude),
                    "longitude": float(longitude),
                    "strength": None,
                    "time": point["date"],
                    "url": _link(sources[0].get("url"), "https://eonet.gsfc.nasa.gov/"),
                }
            )
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    return events


def _fetch(name: str, url: str, parse) -> list[dict] | None:
    asked, events = _cache.get(name, (None, []))
    if asked is not None and time.monotonic() - asked < CACHE_SECONDS:
        return events
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "orbivect/0.1"})
        with urllib.request.urlopen(request, timeout=20) as response:
            events = parse(json.load(response))
    except Exception as error:  # keep the older data if there is any
        logger.warning("Could not read %s: %s", name, error)
        return events or None
    _cache[name] = (time.monotonic(), events)
    return events


def get_disasters() -> list[dict] | None:
    """Newest first, or None if neither feed could be read."""
    with ThreadPoolExecutor() as pool:
        results = list(
            pool.map(
                _fetch,
                ("USGS", "EONET"),
                (QUAKES_URL, EVENTS_URL),
                (parse_quakes, parse_events),
            )
        )
    if all(result is None for result in results):
        return None
    events = [event for result in results if result for event in result]
    return sorted(events, key=lambda event: event["time"], reverse=True)[:200]
