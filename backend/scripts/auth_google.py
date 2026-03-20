import os
import sys
from pathlib import Path

# Add backend directory to path so we can import app
sys.path.append(str(Path(__file__).resolve().parent.parent))

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from app.core.config import get_settings

SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']

def authenticate_google():
    """Run the OAuth2 flow to authenticate with Google Calendar."""
    settings = get_settings()
    
    client_id = settings.GOOGLE_CLIENT_ID
    client_secret = settings.GOOGLE_CLIENT_SECRET
    
    if not client_id or not client_secret:
        print("❌ Error: GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set in your .env file.")
        print("Please create these in your Google Cloud Console (APIs & Services -> Credentials).")
        sys.exit(1)

    # We construct the standard Google client_secret.json format in memory
    client_config = {
        "installed": {
            "client_id": client_id,
            "project_id": "ai-digital-assistant",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": client_secret,
            "redirect_uris": ["http://localhost"]
        }
    }

    creds = None
    token_path = Path(__file__).resolve().parent.parent / "token.json"
    
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
            creds = flow.run_local_server(port=0)
            
        # Save the credentials for the next run
        with open(token_path, 'w') as token_file:
            token_file.write(creds.to_json())
            
    print(f"✅ Google Auth Complete! Token saved to: {token_path}")
    print("The backend autonomous system can now securely access your Google Calendar.")

if __name__ == '__main__':
    authenticate_google()
