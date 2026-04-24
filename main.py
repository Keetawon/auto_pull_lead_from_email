"""
main.py — Entry point for the Sena Solar Energy lead-extraction pipeline.

Flow:
  1. Connect to IMAP inbox
  2. Search for emails from the target sender (all or unread-only)
  3. Fetch & filter by keyword
  4. Parse each email body for lead data
  5. Append new (non-duplicate) leads to Google Sheets
  6. Mark processed emails as Read + Starred

Usage:
  python main.py               # normal mode — UNREAD emails only
  python main.py --first-run   # first run   — ALL emails (read + unread)
"""

from __future__ import annotations

import argparse
import logging
import sys

from email_client import (
    connect_email,
    fetch_matching_emails,
    mark_as_read,
    search_from_sender,
)
from parser import Lead, parse_body
from sheet_client import connect_sheet, update_sheet

# ─────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("pipeline")


def run(first_run: bool = False) -> None:
    """Execute the full pipeline once.

    Parameters
    ----------
    first_run:
        If True, fetch ALL emails from the sender (read + unread)
        instead of only UNSEEN ones.  Useful for the very first
        invocation to back-fill leads that were already read.
    """

    unread_only = not first_run

    # ── Step 1: Email ──
    logger.info("═══ Starting lead-extraction pipeline ═══")
    if first_run:
        logger.info("🔄 FIRST-RUN mode — fetching ALL emails (read + unread).")
    try:
        imap = connect_email()
    except Exception as exc:
        logger.error("Failed to connect to IMAP: %s", exc)
        sys.exit(1)

    try:
        uids = search_from_sender(imap, unread_only=unread_only)
        if not uids:
            logger.info("No emails to process. Exiting.")
            return

        matched = fetch_matching_emails(imap, uids)
        if not matched:
            logger.info("No emails matched the keyword filter. Exiting.")
            return

        # ── Step 2: Parse ──
        leads: list[Lead] = []
        for uid, timestamp, body in matched:
            try:
                lead = parse_body(body, timestamp=timestamp)
                if lead:
                    leads.append(lead)
            except Exception as exc:
                logger.error("UID %s: parsing failed — %s", uid, exc)

        if not leads:
            logger.warning("All matched emails failed parsing. Nothing to save.")
            return

        # ── Step 3: Sheet ──
        try:
            worksheet = connect_sheet()
            new_count = update_sheet(worksheet, leads)
            logger.info("Pipeline result: %d new lead(s) saved.", new_count)
        except Exception as exc:
            logger.error("Google Sheets error: %s", exc)
            sys.exit(1)

        # ── Step 4: Mark processed ──
        processed_uids = [uid for uid, _, _ in matched]
        try:
            mark_as_read(imap, processed_uids)
        except Exception as exc:
            logger.warning("Could not mark emails as read: %s", exc)

    finally:
        try:
            imap.logout()
            logger.info("IMAP connection closed.")
        except Exception:
            pass

    logger.info("═══ Pipeline finished ═══")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Sena Solar Lead Extraction Pipeline")
    ap.add_argument(
        "--first-run",
        action="store_true",
        help="Fetch ALL emails (read + unread) instead of only unread. "
             "Use this on the very first run to back-fill existing leads.",
    )
    args = ap.parse_args()
    run(first_run=args.first_run)
