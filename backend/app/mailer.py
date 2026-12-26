"""Send email through any SMTP service. Settings come from .env."""

import os
import smtplib
import ssl
from email.message import EmailMessage


def is_configured() -> bool:
    return all(os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"))


def app_url() -> str:
    return (os.environ.get("APP_URL") or "http://localhost:5173").rstrip("/")


def send(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = os.environ.get("SMTP_FROM") or os.environ["SMTP_USER"]
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    port = int(os.environ.get("SMTP_PORT") or 587)
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=20) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(message)
