import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

from .countries import mentions
from .news import get_articles

app = FastAPI(title="Global News Tracker")

COUNTRY_NAMES: list[str] = json.loads(
    (Path(__file__).parent / "country_names.json").read_text(encoding="utf-8")
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/news")
def news(country: str = Query(min_length=2, max_length=60)) -> dict:
    articles = get_articles()
    if articles is None:
        raise HTTPException(502, "Could not reach the news feeds")

    matches = [
        {key: article[key] for key in ("title", "url", "source", "published")}
        for article in articles
        if mentions(f"{article['title']} {article['summary']}", country)
    ]
    return {"country": country, "articles": matches[:20]}


@app.get("/api/activity")
def activity() -> dict:
    """How many current headlines mention each country."""
    articles = get_articles()
    if articles is None:
        raise HTTPException(502, "Could not reach the news feeds")

    texts = [f"{article['title']} {article['summary']}" for article in articles]
    counts = {
        name: sum(mentions(text, name) for text in texts) for name in COUNTRY_NAMES
    }
    return {"counts": {name: count for name, count in counts.items() if count}}
