"""After a prayer request is saved: copy it to the church's Google Sheet and
send emails through Brevo. Runs in a background thread so the visitor gets
an instant reply, and never raises: the request is already safe in the
database whatever happens here."""

import html
import logging
import threading

import requests
from django.conf import settings

log = logging.getLogger(__name__)

BREVO_URL = "https://api.brevo.com/v3/smtp/email"
TIMEOUT = 15


def request_id(prayer):
    return f"PR-{prayer.pk:05d}"


def push_to_sheet(prayer):
    url, token = settings.PRAYER_SHEET_WEBHOOK_URL, settings.PRAYER_SHEET_TOKEN
    if not (url and token):
        return False
    payload = {
        "token": token,
        "request_id": request_id(prayer),
        "received_on": prayer.created_at.astimezone().strftime("%d %b %Y, %I:%M %p"),
        "name": prayer.full_name,
        "mobile": prayer.phone,
        "email": prayer.email,
        "request": prayer.request_text,
        "keep_private": "Yes" if prayer.is_confidential else "No",
    }
    resp = requests.post(url, json=payload, timeout=TIMEOUT)
    ok = resp.ok and '"ok":true' in resp.text.replace(" ", "")
    if not ok:
        log.warning("Prayer sheet sync failed: %s %s", resp.status_code, resp.text[:200])
    return ok


def _send(to_email, to_name, subject, html_body, reply_to=None):
    payload = {
        "sender": {"email": settings.BREVO_SENDER_EMAIL, "name": settings.BREVO_SENDER_NAME},
        "to": [{"email": to_email, "name": to_name or to_email}],
        "subject": subject,
        "htmlContent": html_body,
    }
    if reply_to:
        payload["replyTo"] = reply_to
    resp = requests.post(
        BREVO_URL, json=payload, timeout=TIMEOUT,
        headers={"api-key": settings.BREVO_API_KEY, "accept": "application/json"},
    )
    if not resp.ok:
        log.warning("Brevo email failed: %s %s", resp.status_code, resp.text[:200])
    return resp.ok


def _frame(inner):
    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;'
        'color:#1b2340;line-height:1.6">'
        '<div style="background:#070F33;color:#D9BF86;padding:18px 24px;font-size:18px;'
        'letter-spacing:.06em">JOSHUA GUMMALLA MINISTRIES</div>'
        f'<div style="padding:24px">{inner}</div>'
        '<div style="padding:14px 24px;font-size:12px;color:#6b7390;border-top:1px solid #e6e2d6">'
        'Penuel Gospel Church, Gandhamguda, Hyderabad · '
        '<a href="https://jgm.church" style="color:#A8823F">jgm.church</a></div></div>'
    )


def confirmation_html(prayer):
    name = html.escape(prayer.full_name.split()[0] if prayer.full_name.split() else "friend")
    return _frame(
        f"<p>Dear {name},</p>"
        "<p>Thank you for sharing your prayer request with us. We have received it, "
        "and our prayer team will be praying for you.</p>"
        "<p><em>“The Lord is near to all who call on him.” Psalm 145:18</em></p>"
        "<p>You are welcome to join us in prayer: Prayer Warfare is live on YouTube every "
        "Monday to Saturday at 5 AM, and Sunday services are at 6, 8 and 10 AM and 6 PM.</p>"
        f"<p style=\"color:#6b7390;font-size:13px\">Reference: {request_id(prayer)}</p>"
        "<p>With love and prayers,<br>Joshua Gummalla Ministries</p>"
    )


def team_html(prayer):
    e = html.escape
    rows = [
        ("Reference", request_id(prayer)),
        ("Name", prayer.full_name),
        ("Mobile", prayer.phone or "—"),
        ("Email", prayer.email or "—"),
        ("Keep private", "Yes" if prayer.is_confidential else "No"),
    ]
    table = "".join(
        f'<tr><td style="padding:4px 12px 4px 0;color:#6b7390">{e(k)}</td><td>{e(v)}</td></tr>'
        for k, v in rows
    )
    return _frame(
        "<p>A new prayer request came in through the website.</p>"
        f"<table>{table}</table>"
        f'<p style="white-space:pre-wrap;background:#f6f3ea;padding:14px">{e(prayer.request_text)}</p>'
    )


def send_emails(prayer):
    if not settings.BREVO_API_KEY:
        return
    if prayer.email:
        _send(prayer.email, prayer.full_name,
              "We received your prayer request", confirmation_html(prayer))
    if settings.PRAYER_TEAM_EMAIL:
        reply = {"email": prayer.email, "name": prayer.full_name} if prayer.email else None
        _send(settings.PRAYER_TEAM_EMAIL, "Prayer team",
              f"New prayer request from {prayer.full_name} ({request_id(prayer)})",
              team_html(prayer), reply_to=reply)


def run(prayer):
    for step in (push_to_sheet, send_emails):
        try:
            step(prayer)
        except Exception:  # never let follow-up break the form
            log.exception("Prayer request follow-up step %s failed", step.__name__)


def start(prayer):
    threading.Thread(target=run, args=(prayer,), daemon=True).start()
