import re
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app import main, mailer, subscribers
from app.categories import classify
from app.search import filter_articles

client = TestClient(main.app)


def article(title, source="BBC", published=None):
    return {
        "title": title,
        "summary": "",
        "url": "https://example.com/" + title.replace(" ", "-"),
        "source": source,
        "published": published or datetime.now(timezone.utc).isoformat(),
    }


ARTICLES = [
    article("India wins cricket world cup"),
    article("Russia missile attack", "DW", "2000-01-01T00:00:00+00:00"),
]


def test_classify():
    assert classify("India wins cricket world cup") == "Sports"
    assert classify("Something happened") == "General"
    assert classify("Six killed in road accident") != "War & Conflict"


def test_filters():
    assert len(filter_articles(ARTICLES, hours=24)) == 1
    assert len(filter_articles(ARTICLES, q="missile", source="DW")) == 1
    assert len(filter_articles(ARTICLES, categories=["Sports"], country="India")) == 1


def test_news_filter_and_sort(monkeypatch):
    monkeypatch.setattr(main, "get_articles", lambda: ARTICLES)
    body = client.get("/api/news?sort=oldest").json()
    assert body["total"] == 2
    assert body["articles"][0]["source"] == "DW"
    assert client.get("/api/news?sort=bad").status_code == 422


def test_subscription_needs_confirmation(monkeypatch, tmp_path):
    sent = []
    monkeypatch.setenv("DB_PATH", str(tmp_path / "s.db"))
    monkeypatch.setattr(mailer, "is_configured", lambda: True)
    monkeypatch.setattr(mailer, "send", lambda *a: sent.append(a))
    body = {"email": "a@example.com", "topics": ["Sports"]}
    assert client.post("/api/subscribe", json=body).status_code == 200
    token = re.search(r"token=([\w-]+)", sent[0][2]).group(1)

    assert subscribers.send_due_digests(ARTICLES) == 0  # not confirmed yet
    client.get(f"/api/confirm?token={token}")
    assert subscribers.send_due_digests(ARTICLES) == 0  # opening the link is not enough
    client.post(f"/api/confirm?token={token}")
    assert subscribers.send_due_digests(ARTICLES) == 1
    assert subscribers.send_due_digests(ARTICLES) == 0  # once a day
    client.post(f"/api/unsubscribe?token={token}")
    assert not subscribers.unsubscribe(token)


def test_bad_email_is_rejected():
    body = {"email": "a@b.com\nBcc: x@y.com", "topics": ["Sports"]}
    assert client.post("/api/subscribe", json=body).status_code == 422
