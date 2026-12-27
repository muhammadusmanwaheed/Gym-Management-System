# Gym-Management-System

Gym Membership & Attendance Manager. A first-semester BSCS Python project.

## Features
- Secure admin and member logins
- Members, packages and memberships with manual expiry dates
- Attendance with multiple members inside at once
- Trainers and session bookings
- Payments, daily in-app fee reminders and reports

## Technologies
Python, Streamlit, SQLite

## Run on Windows
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Before the first run, create `.streamlit/secrets.toml` (never commit it):
```toml
[admin]
username = "admin"
password = "CHANGE_THIS_PASSWORD"
```

## Daily reminders
`daily_reminders.py` can be run daily with Windows Task Scheduler.

## Limitations
- SQLite files may be lost on Streamlit Community Cloud
- The Windows scheduled task does not update an online database
- There is no limit on repeated login attempts

## Screenshots
_To be added_