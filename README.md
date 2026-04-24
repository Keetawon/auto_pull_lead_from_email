# 🔆 Sena Solar Leads — Auto Pull from Email

Automated Python pipeline that extracts solar installation lead data from
incoming emails and saves them into a Google Sheet.

---

## 📋 What It Does

1. **Connects** to `smartify@senxgroup.com` via IMAP.
2. **Searches** for UNREAD emails from `sales@senasolarenergy.com`.
3. **Filters** by keyword: _"มีผู้สนใจติดตั้งโซลาร์ กับ Sena Solar Energy"_.
4. **Parses** the body with regex to extract:
   - ชื่อ - นามสกุล, อีเมล, เบอร์โทรศัพท์, Line ID,
     จังหวัด, ประเภทที่อยู่, ค่าไฟต่อเดือน, รูปแบบหลังคา, Timestamp
5. **Appends** new leads to Google Sheet _"Sena_Solar_Leads_Database"_ (duplicates by email/phone are skipped).
6. **Marks** processed emails as Read + ★ Starred.

---

## 🗂 Project Structure

```
auto_pull_lead_from_email/
├── .env.example              # Template for environment variables
├── .github/
│   └── workflows/
│       └── daily_lead_pull.yml  # GitHub Actions cron job
├── config.py                 # Loads .env, exposes settings
├── email_client.py           # IMAP connect / search / fetch / mark
├── parser.py                 # Regex parser → Lead dataclass
├── sheet_client.py           # gspread auth / duplicate check / append
├── main.py                   # Pipeline entry point
├── requirements.txt          # Python dependencies
└── README.md
```

---

## ⚙️ Setup

### 1. Clone & Install

```bash
git clone <repo-url>
cd auto_pull_lead_from_email
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Variables

Copy the template and fill in your credentials:

```bash
cp .env.example .env
```

| Variable                     | Description                              |
| ---------------------------- | ---------------------------------------- |
| `IMAP_SERVER`                | `webmail.senxgroup.com` (สำหรับเซิร์ฟเวอร์ Zimbra ของบริษัท) |
| `IMAP_PORT`                  | `993` (พอร์ตมาตรฐานสำหรับ IMAP SSL)      |
| `EMAIL_ADDRESS`              | `smartify@senxgroup.com`                 |
| `EMAIL_PASSWORD`             | **รหัสผ่านเข้าอีเมลปกติ** (รหัสเดียวกับที่ใช้ล็อกอินหน้าเว็บ Zimbra) *ยกเว้นถ้าระบบบังคับใช้ 2FA อาจต้องติดต่อ IT ขอ App Password* |
| `GOOGLE_SHEET_NAME`          | `Sena_Solar_Leads_Database`              |
| `GOOGLE_SERVICE_ACCOUNT_FILE`| Path to your Service Account JSON key    |

### 3. Google Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → Create a project.
2. Enable **Google Sheets API** and **Google Drive API**.
3. Create a **Service Account** → Download the JSON key → save as `service_account.json`.
4. **Share** the Google Sheet with the Service Account email (e.g. `xxxxx@project.iam.gserviceaccount.com`) as **Editor**.

### 4. Run

```bash
python main.py
```

---

## 🕐 Scheduling

### Option A — GitHub Actions (recommended)

The workflow is already included at `.github/workflows/daily_lead_pull.yml`.

**Add these GitHub Secrets** (Settings → Secrets and variables → Actions):

| Secret              | Value                                                 |
| ------------------- | ----------------------------------------------------- |
| `IMAP_SERVER`       | Your IMAP server hostname                             |
| `IMAP_PORT`         | `993`                                                 |
| `EMAIL_ADDRESS`     | `smartify@senxgroup.com`                              |
| `EMAIL_PASSWORD`    | App password                                          |
| `GOOGLE_SHEET_NAME` | `Sena_Solar_Leads_Database`                           |
| `GOOGLE_SA_JSON`    | Full contents of `service_account.json` (paste as-is) |

The workflow runs **daily at 08:00 AM Bangkok time** and can also be triggered manually.

### Option B — Linux Cron Job

```bash
# Open crontab
crontab -e

# Add this line (runs daily at 08:00 AM server time)
0 8 * * * cd /path/to/auto_pull_lead_from_email && /path/to/venv/bin/python main.py >> cron.log 2>&1
```

### Option C — Windows Task Scheduler

1. Open **Task Scheduler** → Create Basic Task.
2. Set trigger to **Daily** at 08:00 AM.
3. Action → Start a program:
   - Program: `C:\path\to\venv\Scripts\python.exe`
   - Arguments: `main.py`
   - Start in: `D:\Personal\workspace\auto_pull_lead_from_email`

---

## 🛡️ Error Handling

- **IMAP connection failures** — logged and exit with code 1.
- **Parsing errors** — individual emails are skipped, others continue.
- **Google Sheets errors** — logged and exit with code 1.
- **Mark-as-read failures** — logged as warning, does not block pipeline.

---

## 📄 License

Internal use — SenX Group.
