from fastapi import FastAPI, HTTPException, Query

from .countries import mentions
from .news import get_articles

app = FastAPI(title="Global News Tracker")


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
