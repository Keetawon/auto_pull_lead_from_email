"""
Configuration loader — reads all sensitive settings from .env
"""

import os
from dotenv import load_dotenv

load_dotenv(override=True)


# ── IMAP ──
IMAP_SERVER: str = os.getenv("IMAP_SERVER", "imap.your-provider.com")
IMAP_PORT: int = int(os.getenv("IMAP_PORT", "993"))
EMAIL_ADDRESS: str = os.getenv("EMAIL_ADDRESS", "")
EMAIL_PASSWORD: str = os.getenv("EMAIL_PASSWORD", "")

# ── Sender & keyword filter ──
SENDER_ADDRESS: str = "sales@senasolarenergy.com"
KEYWORD: str = "มีผู้สนใจติดตั้งโซลาร์ กับ Sena Solar Energy"

# ── Google Sheets ──
GOOGLE_SHEET_NAME: str = os.getenv("GOOGLE_SHEET_NAME", "Sena_Solar_Leads_Database")
GOOGLE_SERVICE_ACCOUNT_FILE: str = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")

# ── Sheet header row (order matters) ──
SHEET_HEADERS: list[str] = [
    "Timestamp",
    "ชื่อ - นามสกุล",
    "อีเมล",
    "เบอร์โทรศัพท์",
    "Line ID",
    "ที่อยู่ตามจังหวัด",
    "ประเภทที่อยู่อาศัย",
    "ค่าไฟต่อเดือน (บิลค่าไฟ)",
    "รูปแบบหลังคา",
]
