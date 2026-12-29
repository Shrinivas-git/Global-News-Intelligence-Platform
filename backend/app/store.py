"""Keep a week of headlines in SQLite, so old news is not lost on refresh."""

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

KEEP_DAYS = 7
FIELDS = ("url", "title", "summary", "source", "published", "image")


def _path() -> str:
    folder = Path(os.environ.get("DB_PATH") or "subscribers.db").parent
    return str(folder / "news.db")


def with_history(live: list[dict]) -> list[dict]:
    """Save the live articles; return them plus stored ones that left the feeds."""
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=KEEP_DAYS)).isoformat()
    connection = sqlite3.connect(_path())
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS articles (url TEXT PRIMARY KEY,"
                " title TEXT, summary TEXT, source TEXT, published TEXT, seen TEXT,"
                " image TEXT)"
            )
            # A database made before pictures were kept has no column for them.
            columns = [row["name"] for row in connection.execute("PRAGMA table_info(articles)")]
            if "image" not in columns:
                connection.execute("ALTER TABLE articles ADD COLUMN image TEXT")
            connection.executemany(
                "INSERT INTO articles (url, title, summary, source, published, seen, image)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (url) DO UPDATE SET image = excluded.image"
                " WHERE excluded.image != ''",
                [
                    # Only a short snippet of the publisher's text is stored.
                    (a["url"], a["title"], a["summary"][:400], a["source"],
                     a["published"], now.isoformat(), a.get("image", ""))
                    for a in live
                ],
            )
            connection.execute("DELETE FROM articles WHERE seen < ?", (cutoff,))
            rows = connection.execute(
                "SELECT * FROM articles WHERE COALESCE(published, seen) >= ?", (cutoff,)
            ).fetchall()
    finally:
        connection.close()

    current = {a["url"] for a in live}
    return live + [
        {k: r[k] or ("" if k == "image" else r[k]) for k in FIELDS}
        for r in rows
        if r["url"] not in current
    ]
