"""Email subscribers, kept in a small SQLite file.

A subscription does nothing until the owner of the address confirms it.
"""

import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager

from . import email_template, mailer
from .search import filter_articles, sort_articles

DIGEST_SECONDS = 24 * 3600
RESEND_SECONDS = 600


@contextmanager
def _db():
    connection = sqlite3.connect(os.environ.get("DB_PATH") or "subscribers.db")
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE IF NOT EXISTS subscribers (
            email TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL,
            topics TEXT, pending TEXT, asked_at REAL, sent_at REAL)"""
    )
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def request_subscription(email: str, topics: list[str], country: str) -> None:
    """Store the choice as pending and email a confirmation link."""
    choice = json.dumps({"topics": topics, "country": country})
    now = time.time()
    with _db() as db:
        row = db.execute("SELECT * FROM subscribers WHERE email=?", (email,)).fetchone()
        if row and now - (row["asked_at"] or 0) < RESEND_SECONDS:
            return  # do not let anyone flood an inbox
        token = row["token"] if row else secrets.token_urlsafe(32)
        db.execute(
            """INSERT INTO subscribers (email, token, pending, asked_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(email) DO UPDATE SET pending=?, asked_at=?""",
            (email, token, choice, now, choice, now),
        )
    mailer.send(
        email,
        "Confirm your Orbivect news updates",
        f"Someone asked for daily Orbivect news updates for this address.\n\n"
        f"Confirm: {mailer.app_url()}/api/confirm?token={token}\n\n"
        f"If it was not you, ignore this email.",
        email_template.confirmation(f"{mailer.app_url()}/api/confirm?token={token}"),
    )


def confirm(token: str) -> bool:
    with _db() as db:
        return bool(
            db.execute(
                "UPDATE subscribers SET topics=pending, pending=NULL "
                "WHERE token=? AND pending IS NOT NULL",
                (token,),
            ).rowcount
        )


def unsubscribe(token: str) -> bool:
    """Delete the address completely."""
    with _db() as db:
        return bool(
            db.execute("DELETE FROM subscribers WHERE token=?", (token,)).rowcount
        )


def send_due_digests(articles: list[dict]) -> int:
    """Email each confirmed subscriber at most once a day."""
    now = time.time()
    with _db() as db:
        due = db.execute(
            "SELECT * FROM subscribers WHERE topics IS NOT NULL "
            "AND (sent_at IS NULL OR sent_at < ?)",
            (now - DIGEST_SECONDS,),
        ).fetchall()

    sent = 0
    for row in due:
        choice = json.loads(row["topics"])
        matches = sort_articles(
            filter_articles(
                articles,
                country=choice["country"],
                categories=choice["topics"],
                hours=24,
            ),
            "newest",
        )[:5]
        if not matches:
            continue
        lines = [f"- {a['title']} ({a['source']})\n  {a['url']}" for a in matches]
        mailer.send(
            row["email"],
            "Your daily Orbivect news update",
            "\n\n".join(lines)
            + f"\n\nUnsubscribe: {mailer.app_url()}/api/unsubscribe?token={row['token']}",
            email_template.digest(
                matches,
                mailer.app_url(),
                f"{mailer.app_url()}/api/unsubscribe?token={row['token']}",
            ),
        )
        with _db() as db:
            db.execute(
                "UPDATE subscribers SET sent_at=? WHERE email=?", (now, row["email"])
            )
        sent += 1
    return sent
