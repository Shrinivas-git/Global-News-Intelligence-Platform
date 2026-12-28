"""Filter and sort articles. Used by the API and by the email digest."""

from functools import lru_cache
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .categories import classify
from .countries import mentions
from .trade import is_trade

COUNTRY_NAMES: list[str] = json.loads(
    (Path(__file__).parent / "country_names.json").read_text(encoding="utf-8")
)


def category_of(article: dict) -> str:
    if "category" not in article:
        article["category"] = classify(article["title"], article["summary"])
    return article["category"]


# The feeds are read again every few minutes and mostly hold the same stories,
# so what a text mentions is kept rather than searched for again.
@lru_cache(maxsize=20_000)
def _countries_in(text: str) -> tuple[str, ...]:
    return tuple(name for name in COUNTRY_NAMES if mentions(text, name))


def countries_of(article: dict) -> list[str]:
    # Worked out once per article, then remembered.
    if "countries" not in article:
        text = f"{article['title']} {article['summary']}"
        article["countries"] = list(_countries_in(text))
    return article["countries"]


def filter_articles(
    articles: list[dict],
    country: str = "",
    categories: list[str] | None = None,
    q: str = "",
    hours: int = 0,
    source: str = "",
    trade: bool = False,
) -> list[dict]:
    since = (
        (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        if hours
        else ""
    )
    # A word must start a word: "rice" finds "rice", not "price".
    words = [re.compile(rf"(?<!\w){re.escape(w)}") for w in q.lower().split()]

    def keep(article: dict) -> bool:
        if since and (article["published"] or "") < since:
            return False
        if source and article["source"] != source:
            return False
        if categories and category_of(article) not in categories:
            return False
        if words:
            text = f"{article['title']} {article['summary']}".lower()
            if not all(word.search(text) for word in words):
                return False
        if trade and not is_trade(article["title"], article["summary"]):
            return False
        return not country or country in countries_of(article)

    return [article for article in articles if keep(article)]


def sort_articles(articles: list[dict], sort: str) -> list[dict]:
    newest = sorted(articles, key=lambda a: a["published"] or "", reverse=True)
    if sort == "oldest":
        return newest[::-1]
    if sort == "source":
        return sorted(newest, key=lambda a: a["source"].lower())
    return newest
