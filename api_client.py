import requests
import os
import logging
from dotenv import load_dotenv

load_dotenv()

class ApiClient:
    def __init__(self, logger):
        self.logger = logger
        self.base_url = os.getenv('WBL_API_BASE_URL', 'https://api.whitebox-learning.com/api').rstrip('/')
        self.email = os.getenv('WBL_EMAIL')
        self.password = os.getenv('WBL_PASSWORD')
        self.token = None

    def login(self):
        """Authenticate and get JWT token."""
        if self.token:
            return self.token
        
        self.logger.info(f"Authenticating with WBL API: {self.email}")
        
        # We'll try a few common patterns since the exact endpoint isn't confirmed
        endpoints = ["/login", "/auth/login", "/token"]
        
        for ep in endpoints:
            url = f"{self.base_url}{ep}"
            data = {"username": self.email, "password": self.password}
            
            try:
                # Try form-data first (standard for FastAPI OAuth2)
                response = requests.post(url, data=data)
                if response.status_code == 422 or response.status_code == 405:
                    self.logger.debug(f"Attempt via {ep} (form-data) failed with {response.status_code}. Details: {response.text}")
                    # Try JSON
                    response = requests.post(url, json=data)
                
                if response.status_code == 200:
                    result = response.json()
                    self.token = result.get('access_token') or result.get('token')
                    if self.token:
                        self.logger.info(f"Successfully logged in via {ep}")
                        return self.token
                else:
                    self.logger.debug(f"Attempt via {ep} (JSON) failed with {response.status_code}. Details: {response.text}")
                
            except Exception as e:
                continue
                
        self.logger.error("All login attempts failed. Please verify the API base URL and credentials.")
        return None

    def _get_headers(self):
        token = self.login()
        if not token:
            return {}
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def search_candidate_by_email(self, email):
        """
        Search for a candidate by email using the API.
        """
        url = f"{self.base_url}/candidates/search"
        params = {"term": email}
        
        try:
            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()
            results = response.json().get('data', [])
            
            # The API returns a list. Match exactly on email or secondaryemail if possible.
            # But the requirement says search logic: search candidates by email.
            # Usually the search endpoint handles matches.
            if results:
                # Prioritize primary email match
                for cand in results:
                    if cand.get('email') == email:
                        return cand
                # Fallback to secondary if search returned it
                for cand in results:
                    if cand.get('secondaryemail') == email:
                        return cand
                # Return first match if none of the above matches exactly (fuzzy match)
                return results[0]
            
            return None
        except Exception as e:
            self.logger.error(f"Search candidate failed for {email}: {e}")
            return None

    def update_candidate_folder(self, candidate_id, folder_link):
        """Update the candidate_folder using the PUT endpoint."""
        url = f"{self.base_url}/candidates/{candidate_id}"
        data = {"candidate_folder": folder_link}
        
        try:
            headers = self._get_headers()
            response = requests.put(url, json=data, headers=headers)
            response.raise_for_status()
            self.logger.info(f"Successfully updated candidate {candidate_id} folder link.")
            return True
        except Exception as e:
            self.logger.error(f"Update candidate folder failed for ID {candidate_id}: {e}")
            return False
