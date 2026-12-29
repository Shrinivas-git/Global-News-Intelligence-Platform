"""Coming elections and "today in history", both from Wikipedia (CC BY-SA)."""

import re
import time
from datetime import date

from .facts import _get

KEEP_SECONDS = 12 * 3600
MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()
_kept: dict[str, tuple[float, list]] = {}


def _plain(wikitext: str) -> str:
    """Wiki markup as ordinary text."""
    text = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->|<ref.*$", "", wikitext)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    return re.sub(r"\[http[^\]]*\]|''+", "", text).strip()


def parse_elections(wikitext: str, year: int) -> list[dict]:
    """[{date, country, vote}] from a "national electoral calendar" page."""
    found, day = [], None
    for line in wikitext.splitlines():
        if not line.startswith("*"):
            continue
        text = _plain(line.lstrip("* "))
        dated = re.match(r"(\d{1,2}) (\w+):\s*(.*)", text)
        if dated and dated[2] in MONTHS:
            day = date(year, MONTHS.index(dated[2]) + 1, int(dated[1]))
            text = dated[3]
        elif not line.startswith("**"):
            day = None  # a line without a full date ends the dated one
        country, comma, vote = text.partition(",")
        if day and comma and vote.strip():
            found.append({"date": day.isoformat(), "country": country.strip(), "vote": vote.strip()})
    return found


def parse_history(data: dict) -> list[dict]:
    events = []
    for item in data.get("selected", []):
        pages = item.get("pages") or [{}]
        url = pages[0].get("content_urls", {}).get("desktop", {}).get("page", "")
        events.append({"year": item.get("year"), "text": item["text"], "url": url})
    return events


def _remember(key: str, make) -> list:
    """make() again after some hours; an old answer is better than none."""
    saved = _kept.get(key)
    if saved and time.monotonic() - saved[0] < KEEP_SECONDS:
        return saved[1]
    try:
        _kept[key] = (time.monotonic(), make())
    except Exception:
        if not saved:
            raise
        return saved[1]
    return _kept[key][1]


def _calendar(year: int) -> list[dict]:
    url = f"https://en.wikipedia.org/w/index.php?action=raw&title={year}_national_electoral_calendar"
    return parse_elections(_get(url, lambda r: r.read().decode()), year)


def elections(today: date) -> list[dict]:
    """The next votes, soonest first."""
    listed = _remember(f"elections-{today.year}", lambda: _calendar(today.year))
    later = _remember(f"elections-{today.year + 1}", lambda: _calendar(today.year + 1))
    coming = [e for e in [*listed, *later] if e["date"] >= today.isoformat()]
    return sorted(coming, key=lambda e: e["date"])[:40]


def today_in_history(today: date) -> list[dict]:
    day = f"{today:%m/%d}"
    url = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/" + day
    return _remember(f"history-{day}", lambda: parse_history(_get(url)))
