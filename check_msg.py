import os
from google_auth import get_google_service
from gmail_service import GmailService
import logging

def check_msg():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger('check')
    service = get_google_service('gmail', 'v1', logger)
    msg = service.users().messages().get(userId='me', id='19c915f066bef732').execute()
    headers = msg.get('payload', {}).get('headers', [])
    date = next((h['value'] for h in headers if h['name'] == 'Date'), 'No Date')
    print(f"Date ofprocessed message: {date}")

if __name__ == "__main__":
    check_msg()
