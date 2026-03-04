# Daily Email-to-Drive Automation

This automation pipeline monitors a specific Gmail inbox for candidate emails, downloads attachments, uploads them to Google Drive, and updates a MySQL database with the shared folder link.

## Requirements
- Python 3.7+
- MySQL Database
- Google Cloud Project with Gmail and Drive APIs enabled

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Database**:
   - Copy `.env.example` to `.env`.
   - Fill in your MySQL credentials.

3. **Configure Google API**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/).
   - Create a project and enable **Gmail API** and **Google Drive API**.
   - Create **OAuth 2.0 Client IDs** (Desktop App).
   - Download the `client_secret_xxx.json` and rename it to `credentials.json` in this directory.
   - On the first run, a browser window will open for you to authorize the application. A `token.json` will be saved for future runs.

4. **Run the Script**:
   ```bash
   python main.py
   ```

## Daily Scheduling

### Linux (Cron)
To run every day at 1:00 AM:
```bash
0 1 * * * /usr/bin/python3 /path/to/project/main.py >> /path/to/project/logs/cron.log 2>&1
```

### Windows (Task Scheduler)
1. Open Task Scheduler.
2. Create a Basic Task named "DailyEmailAutomation".
3. Trigger: Daily.
4. Action: Start a program.
   - Program/script: `python.exe` (full path)
   - Add arguments: `main.py`
   - Start in: `/path/to/project/`

## Logic Flow
1. Generate unique Run ID.
2. Fetch unread emails.
3. For each email:
   - Check attachments (Skip if none).
   - Match sender in DB (Primary `email` then `secondaryemail`).
   - Check Drive for folder (Search by email).
   - Create folder if not exists: `{FullName}_{Email}_{YYYY-MM-DD}`.
   - Upload attachments.
   - Update DB `candidate_folder`.
   - Mark email as processed.
4. Print/Log Run Summary.
