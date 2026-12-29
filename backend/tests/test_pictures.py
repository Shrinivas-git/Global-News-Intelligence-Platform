import sqlite3

from app import store
from app.apis import parse_items
from app.news import parse_feed

FEED = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>
<item><title>Sizes</title><link>https://x.test/1</link>
<media:content url="https://x.test/big.jpg?a=1&amp;b=2" width="1200"/>
<media:content url="https://x.test/small.jpg" width="140"/>
<media:content url="https://x.test/tiny.jpg" width="60"/></item>
<item><title>Inline</title><link>https://x.test/2</link>
<description>&lt;img src="https://x.test/in.jpg"&gt; text</description></item>
<item><title>Video only</title><link>https://x.test/3</link>
<enclosure url="https://x.test/a.mp4" type="video/mp4" length="1"/></item>
<item><title>Not secure</title><link>https://x.test/4</link>
<enclosure url="http://x.test/a.jpg" type="image/jpeg" length="1"/></item>
</channel></rss>"""


def test_feed_pictures():
    assert [a["image"] for a in parse_feed("X", FEED)] == [
        "https://x.test/small.jpg", "https://x.test/in.jpg", "", "",
    ]


def test_api_pictures():
    item = {"title": "t", "url": "https://x.test", "urlToImage": "https://x.test/p.jpg"}
    assert parse_items("NewsAPI", [item])[0]["image"] == "https://x.test/p.jpg"
    assert parse_items("Currents", [{**item, "urlToImage": None, "image": "None"}])[0]["image"] == ""


def test_an_older_database_gains_the_picture_column(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "subscribers.db"))
    old = sqlite3.connect(tmp_path / "news.db")
    old.execute(
        "CREATE TABLE articles (url TEXT PRIMARY KEY, title TEXT, summary TEXT,"
        " source TEXT, published TEXT, seen TEXT)"
    )
    old.commit()
    old.close()
    article = {"url": "u", "title": "t", "summary": "", "source": "s",
               "published": None, "image": "https://x.test/p.jpg"}
    store.with_history([article])
    assert store.with_history([])[0]["image"] == "https://x.test/p.jpg"
