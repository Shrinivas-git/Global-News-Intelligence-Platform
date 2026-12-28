import time
from fastapi.testclient import TestClient

from app import main
from app.apis import fetch_service, parse_items
from app.countries import mentions
from app.news import parse_feed

client = TestClient(main.app)

ARTICLE = {
    "title": "Russian talks resume",
    "summary": "",
    "url": "https://example.com/a",
    "source": "BBC",
    "published": None,
}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_country_matching():
    assert mentions("US announces new policy", "United States of America")
    assert not mentions("Join us today", "United States of America")
    assert not mentions("Storm in the Indian Ocean", "India")
    assert not mentions("South Sudan votes", "Sudan")
    assert not mentions("Nigeria election", "Niger")


def test_news_returns_only_matching_articles(monkeypatch):
    monkeypatch.setattr(main, "get_articles", lambda: [ARTICLE])
    assert len(client.get("/api/news?country=Russia").json()["articles"]) == 1
    assert client.get("/api/news?country=India").json()["articles"] == []


def test_news_reports_feed_failure(monkeypatch):
    monkeypatch.setattr(main, "get_articles", lambda: None)
    assert client.get("/api/news?country=India").status_code == 502


def test_parse_feed_skips_unsafe_links():
    rss = b"""<rss version="2.0"><channel>
    <item><title>Good</title><link>https://example.com/1</link></item>
    <item><title>Bad</title><link>javascript:alert(1)</link></item>
    </channel></rss>"""
    assert [a["title"] for a in parse_feed("BBC", rss)] == ["Good"]


def test_activity_counts_mentions(monkeypatch):
    monkeypatch.setattr(main, "get_articles", lambda: [ARTICLE])
    assert client.get("/api/activity").json() == {"counts": {"Russia": 1}}


def test_api_replies_are_normalised():
    [article] = parse_items(
        "Currents",
        [{"title": "T", "url": "https://example.com", "published": "2026-01-02 03:04:05 +0000"}],
    )
    assert article["source"] == "Currents"
    assert article["published"] == "2026-01-02T03:04:05+00:00"


def test_service_without_key_is_skipped(monkeypatch):
    monkeypatch.delenv("GNEWS_API_KEY", raising=False)
    assert fetch_service("GNews") == []


def test_an_old_copy_is_given_at_once_while_new_news_is_fetched(monkeypatch):
    import threading

    from app import news

    fetched = threading.Event()

    def slow_fetch():
        fetched.set()
        return []

    monkeypatch.setattr(news, "_cache", (time.monotonic() - news.CACHE_SECONDS - 1, ["old"]))
    monkeypatch.setattr(news, "_get_articles", slow_fetch)
    assert news.get_articles() == ["old"]
    assert fetched.wait(2)
