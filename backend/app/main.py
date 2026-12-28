import asyncio
import logging
import re
import threading
import time
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import mailer, places, store, subscribers
from .categories import CATEGORIES
from .dedupe import group
from .disasters import get_disasters
from .india import STATES, get_india_articles, states_in
from .news import get_articles
from .search import (
    category_of,
    countries_of,
    filter_articles,
    sort_articles,
)
from .trade import is_trade

logger = logging.getLogger(__name__)


def _send_digests() -> None:
    try:
        articles = _india()  # Indian feeds, with the state of each story
    except HTTPException:
        articles = []
    known = {a["url"] for a in articles}
    articles += [a for a in _articles() if a["url"] not in known]
    subscribers.send_due_digests(articles)


async def _digest_loop() -> None:
    while True:
        if mailer.is_configured():
            try:
                await asyncio.to_thread(_send_digests)
            except Exception:  # try again next time
                logger.exception("Could not send the email updates")
        await asyncio.sleep(900)


def _warm() -> None:
    get_disasters()
    get_india_articles()
    _articles()


async def _warm_loop() -> None:
    """Fetch in advance, so that visitors do not wait for the feeds."""
    while True:
        try:
            await asyncio.to_thread(_warm)
        except Exception as error:  # try again next time
            logger.warning("Could not fetch in advance: %s", error)
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(_: FastAPI):
    tasks = [asyncio.create_task(_digest_loop()), asyncio.create_task(_warm_loop())]
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="Orbivect", lifespan=lifespan)


_history: tuple[list[dict], list[dict]] | None = None


_history_lock = threading.Lock()


def _articles() -> list[dict]:
    """Live articles plus the stored week, newest first."""
    global _history
    live = get_articles()
    if live is None:
        raise HTTPException(502, "Could not reach the news feeds")
    # Rebuild only when the feeds were fetched again.
    with _history_lock:
        if _history is None or _history[0] is not live:
            try:
                merged = store.with_history(live)
            except Exception:  # the site still works without history
                logger.exception("Could not use the news database")
                merged = live
            # Work these out once. Grouping copies articles, so later would be lost.
            for article in merged:
                category_of(article)
                countries_of(article)
            _history = (live, sort_articles(merged, "newest"))
        return _history[1]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/news")
def news(
    country: str = Query("", max_length=60),
    category: str = Query("", max_length=40),
    q: str = Query("", max_length=100),
    hours: int = Query(0, ge=0, le=720),
    source: str = Query("", max_length=80),
    trade: bool = False,
    sort: str = Query("newest", pattern="^(newest|oldest|source)$"),
    limit: int = Query(30, ge=1, le=100),
) -> dict:
    chosen = [category] if category else None
    matches = filter_articles(_articles(), country, chosen, q, hours, source, trade)
    others = filter_articles(_articles(), country, None, q, hours, source, trade)
    return _listing(_articles(), matches, others, sort, limit)


def _listing(
    everything: list[dict],
    matches: list[dict],
    any_category: list[dict],
    sort: str,
    limit: int,
) -> dict:
    """One page of stories, with the numbers the filter buttons show."""
    stories = sort_articles(group(matches), sort)
    # Category counts ignore the category filter, so every button shows its total.
    totals = Counter(category_of(a) for a in group(any_category))
    fields = ("title", "url", "source", "published")
    return {
        "total": len(stories),
        "articles": [
            {
                **{k: a[k] for k in fields},
                "category": category_of(a),
                "also": a["also"],
                "trade": is_trade(a["title"], a["summary"]),
            }
            for a in stories[:limit]
        ],
        "categories": {name: totals[name] for name in CATEGORIES},
        "sources": sorted({a["source"] for a in everything}, key=str.lower),
    }


def _india() -> list[dict]:
    """Indian feeds, plus world-feed stories that name an Indian state."""
    indian = get_india_articles()
    if indian is None:
        raise HTTPException(502, "Could not reach the Indian news feeds")
    known = {a["url"] for a in indian}
    world = []
    for article in _articles():
        text = f"{article['title']} {article['summary']}"
        if article["url"] not in known and "India" in countries_of(article):
            world.append({**article, "states": states_in(text)})
    return indian + world


@app.get("/api/india/news")
def india_news(
    state: str = Query("", max_length=60),
    category: str = Query("", max_length=40),
    q: str = Query("", max_length=100),
    hours: int = Query(0, ge=0, le=720),
    source: str = Query("", max_length=80),
    trade: bool = False,
    sort: str = Query("newest", pattern="^(newest|oldest|source)$"),
    limit: int = Query(30, ge=1, le=100),
) -> dict:
    if state and state not in STATES:
        raise HTTPException(422, "Unknown state")
    everything = _india()
    in_state = [a for a in everything if not state or state in a["states"]]
    chosen = [category] if category else None
    return _listing(
        everything,
        filter_articles(in_state, "", chosen, q, hours, source, trade),
        filter_articles(in_state, "", None, q, hours, source, trade),
        sort,
        limit,
    )


@app.get("/api/india/activity")
def india_activity(
    category: str = Query("", max_length=40),
    q: str = Query("", max_length=100),
    hours: int = Query(0, ge=0, le=720),
    source: str = Query("", max_length=80),
    trade: bool = False,
) -> dict:
    """How many current stories are about each state."""
    matches = filter_articles(
        _india(), "", [category] if category else None, q, hours, source, trade
    )
    return {"counts": Counter(n for a in group(matches) for n in a["states"])}


@app.get("/api/activity")
def activity(
    category: str = Query("", max_length=40),
    q: str = Query("", max_length=100),
    hours: int = Query(0, ge=0, le=720),
    source: str = Query("", max_length=80),
    trade: bool = False,
) -> dict:
    """How many current headlines mention each country."""
    matches = filter_articles(
        _articles(), "", [category] if category else None, q, hours, source, trade
    )
    return {"counts": Counter(n for a in group(matches) for n in countries_of(a))}


class Subscription(BaseModel):
    email: str = Field(max_length=254)
    topics: list[str] = Field(min_length=1, max_length=len(CATEGORIES))
    place_type: str = Field("world", max_length=10)
    place: str = Field("", max_length=60)


_requests: dict[str, list[float]] = defaultdict(list)


@app.post("/api/subscribe")
def subscribe(body: Subscription, request: Request) -> dict:
    email = body.email.strip().lower()
    if not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[a-z]{2,}", email):
        raise HTTPException(422, "Enter a valid email address")
    place = body.place.strip()
    if set(body.topics) - set(CATEGORIES):
        raise HTTPException(422, "Unknown topic")
    if not places.is_valid(body.place_type, place):
        raise HTTPException(422, "Choose a place from the list, or type a city name")
    if not mailer.is_configured():
        raise HTTPException(503, "Email is not set up on this server yet")

    ip = request.client.host if request.client else ""
    recent = [t for t in _requests[ip] if time.time() - t < 3600]
    if len(recent) >= 10:
        raise HTTPException(429, "Too many requests. Try again later")
    _requests[ip] = [*recent, time.time()]

    try:
        subscribers.request_subscription(email, body.topics, body.place_type, place)
    except Exception as error:
        logger.exception("Could not send the confirmation email")
        raise HTTPException(502, "Could not send the email") from error
    return {"message": "Check your inbox and click the link to confirm."}


def _page(message: str, action: str = "", token: str = "") -> HTMLResponse:
    # A button, so that email scanners opening the link change nothing.
    form = (
        f'<form method="post" action="/api/{action}?token={escape(token)}">'
        f"<button>{action.title()}</button></form>"
        if action
        else '<a href="/">Back to the news map</a>'
    )
    return HTMLResponse(
        "<!doctype html><meta charset=utf-8><title>Orbivect news updates</title>"
        "<body style='font-family:system-ui;background:#07111f;color:#dce7f4;"
        f"text-align:center;padding:20vh 20px'><h2>{escape(message)}</h2>{form}"
    )


@app.get("/api/confirm")
def confirm_page(token: str = Query(max_length=100)) -> HTMLResponse:
    return _page("Confirm your daily news updates", "confirm", token)


@app.post("/api/confirm")
def confirm(token: str = Query(max_length=100)) -> HTMLResponse:
    done = subscribers.confirm(token)
    return _page("You are subscribed." if done else "This link is no longer valid.")


@app.get("/api/unsubscribe")
def unsubscribe_page(token: str = Query(max_length=100)) -> HTMLResponse:
    return _page("Stop the news updates?", "unsubscribe", token)


@app.post("/api/unsubscribe")
def unsubscribe(token: str = Query(max_length=100)) -> HTMLResponse:
    done = subscribers.unsubscribe(token)
    return _page("Your email was removed." if done else "Already removed.")


@app.get("/api/brief")
def brief(country: str = Query(max_length=60)) -> dict:
    """An automatic summary made by counting, not written by AI."""
    stories = group(filter_articles(_articles(), country, hours=24))
    topics = Counter(category_of(a) for a in stories if category_of(a) != "General")
    widest = sorted(stories, key=lambda a: len(a["also"]), reverse=True)[:3]
    return {
        "total": len(stories),
        "topics": [name for name, _ in topics.most_common(2)],
        "top": [{"title": a["title"], "url": a["url"]} for a in widest],
    }


@app.get("/api/stats")
def stats() -> dict:
    """Numbers for the charts, over the stored week."""
    stories = group(_articles())
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=n)).isoformat() for n in range(6, -1, -1)]
    per_day = Counter((a["published"] or "")[:10] for a in stories)
    countries = Counter(n for a in stories for n in countries_of(a))
    topics = Counter(category_of(a) for a in stories)
    return {
        "days": [{"name": d[5:], "count": per_day[d]} for d in days],
        "countries": [{"name": n, "count": c} for n, c in countries.most_common(8)],
        "categories": [{"name": n, "count": c} for n, c in topics.most_common()],
    }


@app.get("/api/disasters")
def disasters() -> dict:
    events = get_disasters()
    if events is None:
        raise HTTPException(502, "Could not reach the disaster feeds")
    return {"events": events}
