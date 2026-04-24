"""
parser.py — Regex-based extraction of lead fields from an email body.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, fields
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Lead:
    """Represents one lead extracted from an email."""

    timestamp: str = ""
    customer_name: str = ""
    email: str = ""
    phone: str = ""
    line_id: str = ""
    province: str = ""
    housing_type: str = ""
    monthly_bill: str = ""
    roof_type: str = ""

    def to_row(self) -> list[str]:
        """Return values in the same order as config.SHEET_HEADERS."""
        return [
            self.timestamp,
            self.customer_name,
            self.email,
            self.phone,
            self.line_id,
            self.province,
            self.housing_type,
            self.monthly_bill,
            self.roof_type,
        ]

    def is_valid(self) -> bool:
        """A lead is valid if it has at least a name and either email or phone."""
        return bool(self.customer_name) and bool(self.email or self.phone)


# ─────────────────────────────────────────────
# Regex patterns
#
# Each pattern looks for the Thai label, optional colon / spaces,
# then captures the rest of the line.
# ─────────────────────────────────────────────
_PATTERNS: dict[str, re.Pattern[str]] = {
    "customer_name": re.compile(
        r"ชื่อ\s*-?\s*นามสกุล\s*[:\s]*(.+)", re.UNICODE
    ),
    "email": re.compile(
        r"อีเมล\s*[:\s]*(.+)", re.UNICODE
    ),
    "phone": re.compile(
        r"เบอร์โทรศัพท์\s*[:\s]*(.+)", re.UNICODE
    ),
    "line_id": re.compile(
        r"Line\s*ID\s*[:\s]*(.+)", re.IGNORECASE | re.UNICODE
    ),
    "province": re.compile(
        r"ที่อยู่ตามจังหวัด\s*[:\s]*(.+)", re.UNICODE
    ),
    "housing_type": re.compile(
        r"ประเภทที่อยู่อาศัย\s*[:\s]*(.+)", re.UNICODE
    ),
    "monthly_bill": re.compile(
        r"ค่าไฟต่อเดือน\s*(?:\(บิลค่าไฟ\))?\s*[:\s]*(.+)", re.UNICODE
    ),
    "roof_type": re.compile(
        r"รูปแบบหลังคา\s*[:\s]*(.+)", re.UNICODE
    ),
}


def parse_body(body: str, timestamp: str = "") -> Optional[Lead]:
    """Extract lead fields from *body* and return a ``Lead`` or ``None``.

    Parameters
    ----------
    body:
        The plain-text (or stripped-HTML) body of the email.
    timestamp:
        The ISO-8601 string of when the email was received.
    """
    lead = Lead(timestamp=timestamp)

    for field_name, pattern in _PATTERNS.items():
        match = pattern.search(body)
        if match:
            value = match.group(1).strip()
            setattr(lead, field_name, value)
        else:
            logger.debug("Field '%s' not found in body.", field_name)

    if not lead.is_valid():
        logger.warning(
            "Parsed lead is invalid (name=%r, email=%r, phone=%r). Skipping.",
            lead.customer_name,
            lead.email,
            lead.phone,
        )
        return None

    logger.info(
        "Parsed lead: %s | %s | %s",
        lead.customer_name,
        lead.email,
        lead.phone,
    )
    return lead
