import json

from fastapi.testclient import TestClient

from app import facts, main

PAGE = """{|class="wikitable"
|-
!scope="row" |{{flag|India}}
|[[President of India|President]] – [[Droupadi Murmu]]
|{{success |[[Prime Minister of India|Prime Minister]] – [[Narendra Modi]]{{efn |See [[A]] – [[B]].}}}}
|-
!scope="row" |{{flag|Mexico}}
|colspan=2 {{success |[[President of Mexico|President]] – [[Claudia Sheinbaum]]}}
|-
!scope="row" |{{flag|Haiti}}
|[[President of Haiti|President]] – ''Vacant''
|{{small|Acting Prime Minister – [[Person (born 1970)|Some Person]]}}
|}"""


def test_leaders_are_read_from_the_list():
    found = facts.parse_leaders(PAGE)
    assert found["India"]["state"] == "Droupadi Murmu"
    assert found["India"]["government"] == "Narendra Modi"
    assert found["Mexico"]["government"] == "Claudia Sheinbaum"
    assert "state" not in found["Haiti"]
    assert found["Haiti"]["government"] == "Some Person"
    assert found["Haiti"]["government_title"] == "Acting Prime Minister"


def test_description_keeps_whole_sentences():
    text = "One  two. " + "Long sentence " * 30 + "here.\nSecond paragraph."
    assert facts.shorten(text) == "One two."


def test_an_incomplete_answer_does_not_replace_the_saved_facts(monkeypatch):
    monkeypatch.setattr(facts, "load", lambda: {"updated": "", "countries": dict.fromkeys("abcde")})
    monkeypatch.setattr(facts, "build", lambda: {"updated": "x", "countries": {"a": {}}})
    assert facts.refresh_if_old() is False


def test_bundled_facts_cover_the_map():
    saved = json.loads(facts.BUNDLED.read_text("utf-8"))["countries"]
    assert len(saved) > 220
    assert saved["India"]["capital"] == ["New Delhi"]


def test_country_profile_counts_recent_stories(monkeypatch):
    story = {
        "title": "Protesters march in Nepal",
        "summary": "",
        "url": "https://example.com/a",
        "source": "A",
        "published": None,
    }
    monkeypatch.setattr(main, "_articles", lambda: [story])
    monkeypatch.setattr(main, "filter_articles", lambda articles, *a, **k: articles)
    client = TestClient(main.app)
    body = client.get("/api/country", params={"name": "Nepal"}).json()
    assert body["facts"]["capital"] == ["Kathmandu"]
    assert body["counts"]["protests"] == 1
    assert client.get("/api/country", params={"name": "Nowhere"}).status_code == 422
