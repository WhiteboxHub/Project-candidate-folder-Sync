from datetime import datetime
import os
from logger import setup_logger, RunSummary
from api_client import ApiClient
from google_auth import get_google_service
from gmail_service import GmailService
from drive_service import DriveService

def main():
    logger, run_id = setup_logger()
    summary = RunSummary(run_id)
    
    logger.info(f"Starting automation run: {run_id}")
    
    api = None
    try:
        # Initialize services
        api = ApiClient(logger)
        gmail_raw = get_google_service('gmail', 'v1', logger)
        drive_raw = get_google_service('drive', 'v3', logger)
        
        gmail = GmailService(gmail_raw, logger)
        drive = DriveService(drive_raw, logger)
        
        # Step 2: Connect to Gmail inbox and fetch new/unread emails
        emails = gmail.fetch_unread_emails_with_attachments()
        summary.total_emails_scanned = len(emails)
        
        for msg_stub in emails:
            msg_id = msg_stub['id']
            msg_detail = gmail.get_email_details(msg_id)
            payload = msg_detail.get('payload', {})
            
            # Match sender email (includes exclusion check for gemini-notes)
            sender_email = gmail.get_sender_email(payload)
            if not sender_email:
                logger.info(f"Skipping excluded or invalid sender for email {msg_id}")
                continue
                
            # Step 3: For each email:
            # Has attachments?
            attachments = gmail.get_attachments(msg_id, payload)
            if not attachments:
                logger.info(f"Email from {sender_email} has no valid attachments. Skipping.")
                continue
            
            # Match sender email using API
            candidate = api.search_candidate_by_email(sender_email)
            
            if not candidate:
                logger.warning(f"No API match for sender: {sender_email}")
                summary.emails_skipped_no_match.append({
                    'email': sender_email,
                    'subject': next((h['value'] for h in payload.get('headers', []) if h['name'] == 'Subject'), 'N/A'),
                    'timestamp': datetime.now().isoformat()
                })
                continue
            
            # Match found
            summary.emails_processed += 1
            full_name = candidate.get('full_name', 'Unknown')
            candidate_id = candidate.get('id')
            
            # Check Google Drive
            existing_folder = drive.find_folder(sender_email)
            
            if existing_folder:
                folder_id = existing_folder['id']
                folder_link = existing_folder.get('webViewLink')
                summary.folders_reused += 1
                logger.info(f"Reusing existing folder for {sender_email}: {folder_id}")
            else:
                date_str = datetime.now().strftime("%Y-%m-%d")
                folder_name = f"{full_name}_{sender_email}_{date_str}"
                parent_id = os.getenv('GOOGLE_DRIVE_PARENT_ID')
                new_folder = drive.create_folder(folder_name, parent_id=parent_id)
                folder_id = new_folder['id']
                folder_link = new_folder.get('webViewLink')
                summary.folders_created += 1
                logger.info(f"Created new folder for {sender_email}: {folder_name} (Parent: {parent_id})")
            
            # Upload all attachments (PDF, Word, JPEG, PNG)
            for att in attachments:
                drive.upload_file(folder_id, att['filename'], att['content'], att['mimeType'])
                logger.info(f"Uploaded {att['filename']} to folder {folder_id}")
            
            # Update the candidate_folder using the API
            updated = api.update_candidate_folder(candidate_id, folder_link)
            if updated:
                summary.db_rows_updated += 1
                logger.info(f"Updated API for candidate ID {candidate_id} with link: {folder_link}")
            
            # Mark the email as processed
            gmail.mark_as_processed(msg_id)
            logger.info(f"Marked email {msg_id} from {sender_email} as processed.")

    except Exception as e:
        logger.error(f"An error occurred during the run: {e}", exc_info=True)
    finally:
        summary.log_summary(logger)

if __name__ == "__main__":
    main()
