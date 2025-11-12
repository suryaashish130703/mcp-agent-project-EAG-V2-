"""
Quick Google Drive Authentication Script
Run this to authenticate Google Drive before using the agent
"""
import sys
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
TOKEN_FILE = Path.home() / '.gdrive-mcp' / 'token.json'
CLIENT_SECRETS_FILE = Path.home() / '.gdrive-mcp' / 'client_secrets.json'

def main():
    print("=" * 60)
    print("Google Drive Authentication")
    print("=" * 60)
    print()
    
    # Check if client secrets exist
    if not CLIENT_SECRETS_FILE.exists():
        print("❌ ERROR: client_secrets.json not found!")
        print()
        print(f"Expected location: {CLIENT_SECRETS_FILE}")
        print()
        print("Please:")
        print("1. Go to Google Cloud Console: https://console.cloud.google.com/")
        print("2. Enable Google Drive API and Google Sheets API")
        print("3. Create OAuth 2.0 credentials (Desktop app)")
        print("4. Download client_secrets.json")
        print(f"5. Place it at: {CLIENT_SECRETS_FILE}")
        return 1
    
    print(f"✓ Found client_secrets.json at: {CLIENT_SECRETS_FILE}")
    print()
    
    creds = None
    
    # Load existing token
    if TOKEN_FILE.exists():
        print(f"✓ Found existing token at: {TOKEN_FILE}")
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            print("✓ Token loaded successfully")
        except Exception as e:
            print(f"⚠️  Could not load token: {e}")
            creds = None
    
    # Check if token is valid
    if creds and creds.valid:
        print("✓ Token is valid!")
        try:
            service = build('drive', 'v3', credentials=creds)
            about = service.about().get(fields='user').execute()
            email = about.get('user', {}).get('emailAddress', '')
            print(f"✓ Authenticated as: {email}")
            print()
            print("✅ Google Drive is ready to use!")
            return 0
        except Exception as e:
            print(f"⚠️  Token validation failed: {e}")
            creds = None
    
    # Need to authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Token expired, refreshing...")
            try:
                creds.refresh(Request())
                print("✓ Token refreshed successfully")
            except Exception as e:
                print(f"⚠️  Token refresh failed: {e}")
                creds = None
        
        if not creds or not creds.valid:
            print("🔐 Starting authentication flow...")
            print()
            print("A browser window will open. Please:")
            print("1. Sign in with your Google account")
            print("2. Click 'Allow' to grant permissions")
            print()
            
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CLIENT_SECRETS_FILE), SCOPES)
                creds = flow.run_local_server(port=0)
                print()
                print("✓ Authentication successful!")
            except Exception as e:
                print(f"❌ Authentication failed: {e}")
                return 1
        
        # Save token
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
        print(f"✓ Token saved to: {TOKEN_FILE}")
    
    # Verify
    try:
        service = build('drive', 'v3', credentials=creds)
        about = service.about().get(fields='user').execute()
        email = about.get('user', {}).get('emailAddress', '')
        print(f"✓ Authenticated as: {email}")
        print()
        print("✅ Google Drive is ready to use!")
        print()
        print("You can now run your agent:")
        print("  python agent.py")
        return 0
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())

