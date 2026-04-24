"""
email_client.py — IMAP connection, search, fetch, and mark-as-read logic.
"""

from __future__ import annotations

import email
import logging
import ssl
from email.header import decode_header
from email.message import Message
from email.utils import parsedate_to_datetime
from typing import Optional

import imapclient
from bs4 import BeautifulSoup

from config import (
    EMAIL_ADDRESS,
    EMAIL_PASSWORD,
    IMAP_PORT,
    IMAP_SERVER,
    KEYWORD,
    SENDER_ADDRESS,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# Connection
# ─────────────────────────────────────────────
def connect_email() -> imapclient.IMAPClient:
    """Open an authenticated IMAP connection and select INBOX."""
    logger.info("Connecting to %s:%s as %s …", IMAP_SERVER, IMAP_PORT, EMAIL_ADDRESS)
    
    # Create an unverified SSL context to bypass self-signed or mismatched certs (Zimbra)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    client = imapclient.IMAPClient(
        IMAP_SERVER, port=IMAP_PORT, ssl=True, ssl_context=ssl_context
    )
    client.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
    client.select_folder("INBOX", readonly=False)
    logger.info("IMAP connection established.")
    return client


# ─────────────────────────────────────────────
# Search
# ─────────────────────────────────────────────
def search_from_sender(
    client: imapclient.IMAPClient, *, unread_only: bool = True
) -> list[int]:
    """Return UIDs of emails from the target sender.

    Parameters
    ----------
    unread_only:
        If True (default), only UNSEEN emails are returned.
        Set to False for a first-run to catch already-read emails.
    """
    criteria: list[str] = ["FROM", SENDER_ADDRESS]
    if unread_only:
        criteria.insert(0, "UNSEEN")

    uids: list[int] = client.search(criteria)
    mode = "unread" if unread_only else "all"
    logger.info("Found %d %s email(s) from %s.", len(uids), mode, SENDER_ADDRESS)
    return uids


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def _decode_subject(msg: Message) -> str:
    """Decode a possibly-encoded Subject header."""
    raw_subject = msg.get("Subject", "")
    parts = decode_header(raw_subject)
    decoded_parts: list[str] = []
    for fragment, charset in parts:
        if isinstance(fragment, bytes):
            decoded_parts.append(fragment.decode(charset or "utf-8", errors="replace"))
        else:
            decoded_parts.append(fragment)
    return " ".join(decoded_parts)


def _extract_text_body(msg: Message) -> str:
    """Walk a MIME message and return the concatenated plain-text body.

    If only HTML parts are present, strip tags with BeautifulSoup.
    """
    plain_parts: list[str] = []
    html_parts: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    plain_parts.append(payload.decode(charset, errors="replace"))
            elif ctype == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    html_parts.append(payload.decode(charset, errors="replace"))
    else:
        ctype = msg.get_content_type()
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
            if ctype == "text/plain":
                plain_parts.append(text)
            elif ctype == "text/html":
                html_parts.append(text)

    if plain_parts:
        return "\n".join(plain_parts)

    # Fallback: convert HTML → plain text
    if html_parts:
        soup = BeautifulSoup("\n".join(html_parts), "html.parser")
        return soup.get_text(separator="\n")

    return ""


# ─────────────────────────────────────────────
# Fetch & Filter
# ─────────────────────────────────────────────
def fetch_matching_emails(
    client: imapclient.IMAPClient, uids: list[int]
) -> list[tuple[int, str, str]]:
    """Fetch messages and return (uid, timestamp, body) for those matching the keyword.

    ``timestamp`` is in ISO-8601 format.
    """
    if not uids:
        return []

    raw_messages = client.fetch(uids, ["RFC822"])
    results: list[tuple[int, str, str]] = []

    for uid, data in raw_messages.items():
        raw_bytes = data.get(b"RFC822") or data.get("RFC822")
        if not raw_bytes:
            logger.warning("UID %s: no RFC822 payload, skipping.", uid)
            continue

        msg = email.message_from_bytes(raw_bytes)
        subject = _decode_subject(msg)
        body = _extract_text_body(msg)

        # Check keyword in subject or body
        if KEYWORD not in subject and KEYWORD not in body:
            logger.debug("UID %s: keyword not found — skipping.", uid)
            continue

        # Parse received datetime
        date_str: Optional[str] = None
        try:
            dt = parsedate_to_datetime(msg["Date"])
            date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            date_str = msg.get("Date", "unknown")

        results.append((uid, date_str, body))
        logger.info("UID %s matched (date=%s).", uid, date_str)

    return results


# ─────────────────────────────────────────────
# Post-processing
# ─────────────────────────────────────────────
def mark_as_read(client: imapclient.IMAPClient, uids: list[int]) -> None:
    """Add the \\Seen flag and ★ star to the given UIDs."""
    if not uids:
        return
    client.add_flags(uids, [imapclient.SEEN])
    client.add_flags(uids, [imapclient.FLAGGED])  # ★ star
    logger.info("Marked %d email(s) as Read + Starred.", len(uids))
