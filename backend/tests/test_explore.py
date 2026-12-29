from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app import almanac, events, main, trends


def story(title, url, source="A", also=(), published="2026-12-28T10:00:00+00:00"):
    return {"title": title, "url": url, "source": source, "published": published,
            "also": [{"source": s, "url": s} for s in also]}


def test_a_timeline_gathers_stories_that_share_two_names():
    stories = [
        story("Why has the US struck Cuba?", "1", also=("B", "C")),
        story("Cuba condemns US attack", "2", published="2026-12-28T11:00:00+00:00"),
        story("US economy grows", "3"),
    ]
    (event,) = events.timelines(stories, datetime(2026, 12, 29, tzinfo=timezone.utc))
    assert event["title"] == "Why has the US struck Cuba?"
    assert [s["url"] for s in event["timeline"]] == ["2", "1"]
    assert event["publishers"] == 3


def test_elections_are_read_with_their_dates():
    text = (
        "==January==\n"
        "* 16 January: [[Elections in Nigeria|Nigeria]], [[x|President]]<ref>a</ref>\n"
        "* 28 February: \n"
        "** [[Elections in Switzerland|Switzerland]], Referendums\n"
        "* [[Elections in Chad|Chad]], Parliament\n"
    )
    assert almanac.parse_elections(text, 2027) == [
        {"date": "2027-01-16", "country": "Nigeria", "vote": "President"},
        {"date": "2027-02-28", "country": "Switzerland", "vote": "Referendums"},
    ]


def test_trends_are_sorted_by_year_and_skip_blanks():
    rows = [{"countryiso3code": "IND", "date": d, "value": v}
            for d, v in (("2025", 3), ("2024", 2), ("2023", None))]
    assert trends.parse(rows, {"IND": "India"}) == {"India": [[2024, 2], [2025, 3]]}


def test_activity_can_be_asked_for_one_day(monkeypatch):
    article = {"title": "Russia talks", "summary": "", "url": "u", "source": "A",
               "published": "2026-12-27T10:00:00+00:00"}
    monkeypatch.setattr(main, "get_articles", lambda: [article])
    client = TestClient(main.app)
    assert client.get("/api/activity?day=2026-12-27").json() == {"counts": {"Russia": 1}}
    assert client.get("/api/activity?day=2026-12-26").json() == {"counts": {}}
    assert client.get("/api/activity?day=nonsense").status_code == 422
