"""The HTML of Orbivect's emails: short, dark and easy to read.

Email programs need tables and inline styles. Headlines come from outside,
so every piece of text is escaped.
"""

from datetime import datetime
from html import escape

COLORS = {
    "War & Conflict": "#f4516c",
    "Politics": "#a78bfa",
    "Diplomacy": "#60a5fa",
    "Economy": "#f7be50",
    "Technology": "#22d3ee",
    "Science": "#818cf8",
    "Health": "#4ade80",
    "Climate & Disasters": "#fb923c",
    "Sports": "#f472b6",
    "Crime": "#d6a37c",
    "General": "#94a3b8",
}


def _button(label: str, url: str) -> str:
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 0">'
        '<tr><td style="border-radius:10px;background:#2dd4bf">'
        f'<a href="{escape(url)}" style="display:inline-block;padding:13px 26px;font-size:14px;'
        f'font-weight:700;color:#04131a;text-decoration:none">{escape(label)}</a>'
        "</td></tr></table>"
    )


def _page(preheader: str, content: str, footer: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="dark"><title>Orbivect</title></head>
<body style="margin:0;padding:0;background:#060d14;color:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#060d14"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#0c1a27;border:1px solid #1b2e40;border-radius:14px;overflow:hidden">
<tr><td style="height:4px;background:#2dd4bf;background:linear-gradient(90deg,#2dd4bf,#f4516c);font-size:0;line-height:0">&nbsp;</td></tr>
<tr><td style="padding:22px 28px;border-bottom:1px solid #1b2e40">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td style="padding-right:14px"><img src="cid:logo" alt="" width="44" height="44" style="display:block;border-radius:10px;border:1px solid #1b2e40"></td>
<td><div style="font-size:10px;font-weight:700;letter-spacing:1.8px;color:#2dd4bf">LIVE WORLD NEWS</div>
<div style="font-size:22px;font-weight:800;color:#ffffff">Orbivect</div></td>
</tr></table></td></tr>
<tr><td style="padding:28px">{content}</td></tr>
<tr><td align="center" style="padding:22px 28px;background:#07111a;border-top:1px solid #1b2e40;font-size:12px;line-height:1.7;color:#8b9bb4">{footer}</td></tr>
</table></td></tr></table></body></html>"""


def _heading(title: str, intro: str) -> str:
    return (
        f'<h1 style="margin:0 0 6px;font-size:21px;color:#ffffff">{escape(title)}</h1>'
        f'<p style="margin:0 0 8px;font-size:14px;line-height:1.6;color:#8b9bb4">{escape(intro)}</p>'
    )


def digest(
    articles: list[dict], app_url: str, unsubscribe_url: str, note: str = ""
) -> str:
    stories = []
    for article in articles:
        category = article.get("category") or "General"
        stories.append(
            '<div style="padding:20px 0;border-bottom:1px solid #1b2e40">'
            f'<div style="font-size:10px;font-weight:700;letter-spacing:1.4px;text-transform:uppercase;color:{COLORS.get(category, "#94a3b8")}">{escape(category)}</div>'
            f'<a href="{escape(article["url"])}" style="display:block;margin:7px 0;font-size:17px;font-weight:600;line-height:1.45;color:#f1f5f9;text-decoration:none">{escape(article["title"])}</a>'
            f'<div style="font-size:12px;color:#64748b">{escape(article["source"])} &nbsp;&bull;&nbsp; '
            f'<a href="{escape(article["url"])}" style="color:#2dd4bf;text-decoration:none">Read full story &rarr;</a></div></div>'
        )
    today = f"{datetime.now():%d %B %Y}"
    content = (
        _heading("Your news today", f"{today} · {len(articles)} stories picked for your topics.")
        + (
            f'<p style="margin:12px 0 0;padding:12px 14px;border-radius:10px;background:#07111a;font-size:13px;color:#f7be50">{escape(note)}</p>'
            if note
            else ""
        )
        + "".join(stories)
        + '<div style="padding-top:16px">'
        + _button("Open the world map", app_url)
        + "</div>"
    )
    footer = (
        "You get this because you subscribed to Orbivect.<br>"
        f'<a href="{escape(app_url)}" style="color:#2dd4bf;text-decoration:none">Open Orbivect</a> &nbsp;&bull;&nbsp; '
        f'<a href="{escape(unsubscribe_url)}" style="color:#8b9bb4">Unsubscribe</a>'
    )
    return _page(articles[0]["title"], content, footer)


def confirmation(confirm_url: str, summary: str = "") -> str:
    content = _heading(
        "One click to start",
        "Someone asked for daily Orbivect news for this address. Confirm to start getting it.",
    ) + (
        f'<p style="margin:0 0 8px;font-size:14px;color:#f1f5f9">{escape(summary)}</p>'
    ) + _button("Confirm my email", confirm_url)
    return _page(
        "Confirm your Orbivect news updates",
        content,
        "If it was not you, ignore this email. Nothing will be sent.",
    )
