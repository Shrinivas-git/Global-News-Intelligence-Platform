"""Send email through any SMTP service. Settings come from .env."""

import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

LOGO = Path(__file__).parent / "logo.png"


def is_configured() -> bool:
    return all(os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"))


def app_url() -> str:
    return (os.environ.get("APP_URL") or "http://localhost:5173").rstrip("/")


def send(
    to: str, subject: str, body: str, html: str = "", reply_to: str = ""
) -> None:
    message = EmailMessage()
    address = os.environ.get("SMTP_FROM") or os.environ["SMTP_USER"]
    message["From"] = formataddr(("Orbivect", address))
    message["To"] = to
    message["Subject"] = subject
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(body)
    if html:
        message.add_alternative(html, subtype="html")
        # The logo travels inside the email, so it shows without a public website.
        message.get_payload()[1].add_related(
            LOGO.read_bytes(), "image", "png", cid="<logo>"
        )

    port = int(os.environ.get("SMTP_PORT") or 587)
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=20) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(message)
