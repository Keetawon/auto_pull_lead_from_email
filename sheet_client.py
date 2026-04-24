"""
sheet_client.py — Google Sheets integration via gspread + Service Account.
"""

from __future__ import annotations

import logging
from typing import Optional

import gspread
from oauth2client.service_account import ServiceAccountCredentials

from config import GOOGLE_SERVICE_ACCOUNT_FILE, GOOGLE_SHEET_NAME, SHEET_HEADERS
from parser import Lead

logger = logging.getLogger(__name__)

# Google Sheets + Drive scopes
_SCOPES: list[str] = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]


# ─────────────────────────────────────────────
# Connection
# ─────────────────────────────────────────────
def connect_sheet() -> gspread.Worksheet:
    """Authenticate with a Service Account and return the first worksheet.

    If the header row is missing, it will be written automatically.
    """
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        GOOGLE_SERVICE_ACCOUNT_FILE, _SCOPES
    )
    gc = gspread.authorize(creds)
    spreadsheet = gc.open(GOOGLE_SHEET_NAME)
    worksheet = spreadsheet.sheet1
    logger.info("Connected to Google Sheet '%s'.", GOOGLE_SHEET_NAME)

    # Ensure headers exist
    first_row = worksheet.row_values(1)
    if not first_row or first_row != SHEET_HEADERS:
        worksheet.update("A1", [SHEET_HEADERS])
        logger.info("Header row written.")

    return worksheet


# ─────────────────────────────────────────────
# Duplicate detection
# ─────────────────────────────────────────────
def _existing_identifiers(worksheet: gspread.Worksheet) -> set[str]:
    """Return a set of (lowered) emails and phones already in the sheet."""
    all_records = worksheet.get_all_values()
    if len(all_records) <= 1:
        return set()

    identifiers: set[str] = set()
    # Column indices (0-based): email = 2, phone = 3
    for row in all_records[1:]:
        if len(row) > 2 and row[2]:
            identifiers.add(row[2].strip().lower())
        if len(row) > 3 and row[3]:
            identifiers.add(row[3].strip().lower())

    return identifiers


# ─────────────────────────────────────────────
# Append
# ─────────────────────────────────────────────
def update_sheet(worksheet: gspread.Worksheet, leads: list[Lead]) -> int:
    """Append *leads* that are not duplicates. Returns the count of new rows added."""
    if not leads:
        return 0

    existing = _existing_identifiers(worksheet)
    new_rows: list[list[str]] = []

    for lead in leads:
        # Duplicate check: email OR phone already present
        email_lower = lead.email.strip().lower()
        phone_lower = lead.phone.strip().lower()

        if email_lower and email_lower in existing:
            logger.info("Duplicate (email=%s). Skipping.", lead.email)
            continue
        if phone_lower and phone_lower in existing:
            logger.info("Duplicate (phone=%s). Skipping.", lead.phone)
            continue

        new_rows.append(lead.to_row())
        # Add to set so subsequent leads in the same batch are also checked
        if email_lower:
            existing.add(email_lower)
        if phone_lower:
            existing.add(phone_lower)

    if new_rows:
        worksheet.append_rows(new_rows, value_input_option="USER_ENTERED")
        logger.info("Appended %d new lead(s) to the sheet.", len(new_rows))
    else:
        logger.info("No new leads to append (all duplicates).")

    return len(new_rows)
