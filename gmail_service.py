import base64

class GmailService:
    def __init__(self, service, logger):
        self.service = service
        self.logger = logger
        self.label_id = self._get_or_create_label('Processed')

    def _get_or_create_label(self, label_name):
        """Get or create a Gmail label."""
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            for label in labels:
                if label['name'] == label_name:
                    return label['id']
            
            # Create if not found
            label_body = {
                'name': label_name,
                'labelListVisibility': 'labelShow',
                'messageListVisibility': 'show'
            }
            new_label = self.service.users().labels().create(userId='me', body=label_body).execute()
            self.logger.info(f"Created new Gmail label: {label_name}")
            return new_label['id']
        except Exception as e:
            self.logger.warning(f"Could not manage Gmail label: {e}")
            return None

    def fetch_unread_emails_with_attachments(self):
        """Fetch all emails from the last 2 days that haven't been processed."""
        messages = []
        next_page_token = None
        # Search for emails without the 'Processed' label from last 2 days
        # We include read emails too so we can catch previously opened ones
        query = 'newer_than:1d'
        if self.label_id:
            query += f' -label:Processed'
        else:
            query += ' is:unread'
        
        self.logger.info(f"Scanning for emails with query: {query}")
        while True:
            results = self.service.users().messages().list(
                userId='me', q=query, pageToken=next_page_token).execute()
            
            batch = results.get('messages', [])
            messages.extend(batch)
            if len(messages) >= 1000: # Limit safe scan
                 break
            
            next_page_token = results.get('nextPageToken')
            if not next_page_token:
                break
        
        if messages:
            self.logger.info(f"Found {len(messages)} potential emails to check.")
        return messages

    def get_email_details(self, msg_id):
        """Get full email details including headers and parts."""
        return self.service.users().messages().get(userId='me', id=msg_id).execute()

    def get_attachments(self, msg_id, payload):
        """Extract attachments from email payload comprehensively."""
        attachments = []
        
        # Helper to recursively find parts
        def find_attachment_parts(part):
            results = []
            mime = part.get('mimeType', '')
            filename = part.get('filename', '')
            
            # If it has a filename, it's likely an attachment or inline asset
            if filename:
                results.append(part)
            
            # Recurse into sub-parts
            if 'parts' in part:
                for subpart in part['parts']:
                    results.extend(find_attachment_parts(subpart))
            return results

        parts = find_attachment_parts(payload)
        
        for part in parts:
            filename = part['filename']
            mime_type = part.get('mimeType', '')
            
            # Log what we found for debugging
            self.logger.debug(f"Checking part: {filename} ({mime_type})")
            
            # Valid formats: PDF, Word, Images
            valid_extensions = ('.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png')
            is_valid = filename.lower().endswith(valid_extensions)
            
            if is_valid:
                try:
                    self.logger.info(f"   Found valid attachment: {filename} ({mime_type})")
                    if 'data' in part['body']:
                        data = part['body']['data']
                    else:
                        att_id = part['body']['attachmentId']
                        att = self.service.users().messages().attachments().get(
                            userId='me', messageId=msg_id, id=att_id).execute()
                        data = att['data']
                    
                    file_data = base64.urlsafe_b64decode(data.encode('UTF-8'))
                    attachments.append({
                        'filename': filename,
                        'content': file_data,
                        'mimeType': mime_type
                    })
                except Exception as e:
                    self.logger.error(f"   Error downloading attachment {filename}: {e}")
            else:
                self.logger.debug(f"   Skipping part: {filename} ({mime_type})")
                
        return attachments

    def mark_as_processed(self, msg_id):
        """Mark email as read and apply 'Processed' label."""
        add_labels = []
        if self.label_id:
            add_labels.append(self.label_id)
            
        body = {
            'removeLabelIds': ['UNREAD'],
            'addLabelIds': add_labels
        }
        self.service.users().messages().modify(userId='me', id=msg_id, body=body).execute()

    def get_sender_email(self, payload):
        """Extract sender email from headers."""
        headers = payload.get('headers', [])
        sender = None
        for header in headers:
            if header['name'] == 'From':
                from_value = header['value']
                import re
                # Try to extract email from "Name <email@example.com>"
                match = re.search(r'<(.*)>', from_value)
                sender = match.group(1) if match else from_value.strip()
                break
        
        # Filter out specific internal/bot emails
        EXCLUDED_EMAILS = ['gemini-notes@google.com']
        if sender and sender.lower() in [e.lower() for e in EXCLUDED_EMAILS]:
            return None
            
        return sender
