"""The big stories of the last few days, each as a timeline."""

import re
from datetime import datetime, timedelta, timezone

from .dedupe import STOPWORDS

RECENT_HOURS = 72  # a story must be this new to start a timeline
MIN_PUBLISHERS = 3
EVENTS, STEPS = 5, 25
# Capitalised words that do not say what a story is about.
PLAIN = STOPWORDS | frozenset(
    "the why what how who when where live update updates breaking watch video news "
    "el here all this these his her their not can could would should says after before".split()
)


def _names(title: str) -> frozenset[str]:
    """The capitalised words of a title: mostly places, people and groups."""
    words = re.findall(r"\b[A-Z][A-Za-z'’]+|\b[A-Z]{2,}\b", title.replace("U.S.", "US"))
    return frozenset(w.lower().removesuffix("’s").removesuffix("'s") for w in words) - PLAIN


def publishers(story: dict) -> set[str]:
    return {story["source"], *(other["source"] for other in story["also"])}


def timelines(stories: list[dict], now: datetime | None = None) -> list[dict]:
    """stories are grouped articles. Two titles belong to one event when they
    share at least two names."""
    since = ((now or datetime.now(timezone.utc)) - timedelta(hours=RECENT_HOURS)).isoformat()
    named = [(story, _names(story["title"])) for story in stories]
    seeds = sorted(
        (pair for pair in named if (pair[0]["published"] or "") >= since),
        key=lambda pair: (-len(publishers(pair[0])), -len(pair[1])),
    )
    used: set[str] = set()
    events = []
    for seed, names in seeds:
        if seed["url"] in used or len(names) < 2 or len(publishers(seed)) < MIN_PUBLISHERS:
            continue
        steps = [s for s, other in named if s["url"] not in used and len(names & other) >= 2]
        if len(steps) < 2:
            continue  # one article is news, not yet a timeline
        used.update(s["url"] for s in steps)
        steps.sort(key=lambda s: s["published"] or "", reverse=True)
        everyone = set().union(*(publishers(s) for s in steps))
        events.append({
            "title": seed["title"],
            "stories": len(steps),
            "publishers": len(everyone),
            "timeline": [
                {
                    **{k: s[k] for k in ("title", "url", "source", "published")},
                    "image": s.get("image", ""),
                }
                for s in steps[:STEPS]
            ],
        })
        if len(events) == 2 * EVENTS:
            break
    events.sort(key=lambda event: -event["publishers"])
    return events[:EVENTS]
