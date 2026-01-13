# Nepal Passport Appointment Bot 🇳🇵

Automated bot to monitor Nepal passport appointment availability and send email notifications when slots open up.

## Features
- 🔄 Continuous monitoring without page refresh
- 📧 Email notifications via FormSubmit.co
- 🔁 Auto-restart on session timeout
- 📅 Calendar navigation to check multiple dates

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure settings** in `config.json`:
```json
{
    "notification_email": "your-email@example.com",
    "location": {
        "province": "Bagmati",
        "district": "Chitwan",
        "location": "Chitwan"
    }
}
```

3. **Run the bot:**
```bash
python booking_bot.py
```

## Configuration Options

| Option | Description |
|--------|-------------|
| `notification_email` | Email to receive slot alerts |
| `passport_type` | `PP` (34 pages) or `PB` (66 pages) |
| `check_interval_seconds` | How often to check (default: 5) |
| `headless` | Run browser in background (true/false) |
| `location.province` | Province name |
| `location.district` | District name |
| `location.location` | Enrollment center |

## How It Works

1. **Navigates** to https://emrtds.nepalpassport.gov.np/
2. **Clicks** "First Issuance" → Selects passport type → Proceeds
3. **Accepts** consent popup
4. **Sets** your configured location
5. **Monitors** calendar for available time slots
6. **Sends email** when slots are found
7. **Restarts** automatically if session expires

## Email Setup

Uses [FormSubmit.co](https://formsubmit.co) - first time you receive an email, click the confirmation link to activate.

## Files

| File | Purpose |
|------|---------|
| `booking_bot.py` | Main bot logic |
| `email_notifier.py` | Email notification module |
| `config.json` | Configuration settings |
| `requirements.txt` | Python dependencies |

## License
MIT License
