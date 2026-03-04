import os
import io
from googleapiclient.http import MediaIoBaseUpload, MediaFileUpload

class DriveService:
    def __init__(self, service, logger):
        self.service = service
        self.logger = logger

    def find_folder(self, email):
        """Search if a folder containing the sender's email in its name already exists."""
        query = f"mimeType='application/vnd.google-apps.folder' and name contains '{email}' and trashed = false"
        results = self.service.files().list(q=query, spaces='drive', fields='files(id, name, webViewLink)').execute()
        items = results.get('files', [])
        
        if items:
            return items[0]  # Return the first matching folder
        return None

    def create_folder(self, folder_name, parent_id=None):
        """Create a new folder and return its ID and link."""
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        if parent_id:
            file_metadata['parents'] = [parent_id]
            
        folder = self.service.files().create(body=file_metadata, fields='id, webViewLink').execute()
        return folder

    def upload_file(self, folder_id, file_name, content, mime_type):
        """Upload a file to a specific folder."""
        file_metadata = {
            'name': file_name,
            'parents': [folder_id]
        }
        
        media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime_type, resumable=True)
        
        uploaded_file = self.service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        
        return uploaded_file.get('id')
