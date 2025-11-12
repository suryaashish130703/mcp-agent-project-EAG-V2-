from mcp.server.fastmcp import FastMCP
from models import GmailSendInput, GmailSendOutput
import os
import sys
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json
from pathlib import Path

# Google API imports
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    # Don't print in stdio mode - write to stderr instead
    import sys
    sys.stderr.write("Warning: Google API libraries not installed. Install with: pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client\n")
    sys.exit(1)

mcp = FastMCP("Gmail")

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.send']
CREDENTIALS_FILE = Path.home() / '.gmail-mcp' / 'credentials.json'
TOKEN_FILE = Path.home() / '.gmail-mcp' / 'token.json'
CLIENT_SECRETS_FILE = Path.home() / '.gmail-mcp' / 'client_secrets.json'

def get_gmail_service():
    """Get authenticated Gmail service"""
    creds = None
    
    # Check if client secrets exist
    if not CLIENT_SECRETS_FILE.exists():
        error_msg = f"""Gmail credentials not found!

Please set up Gmail OAuth credentials:
1. Go to Google Cloud Console: https://console.cloud.google.com/
2. Enable Gmail API
3. Create OAuth 2.0 credentials (Desktop app)
4. Download client_secrets.json
5. Place it at: {CLIENT_SECRETS_FILE}

Or run: python mcp_server_gmail.py (standalone) to authenticate first."""
        return None, None, error_msg
    
    # Load existing token
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as e:
            # Don't print in stdio mode - it breaks JSON-RPC
            creds = None
    
    # If there are no (valid) credentials available, try to refresh or get new ones
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                # Don't print in stdio mode - it breaks JSON-RPC
                creds = None
        
        # If still no valid creds, need to authenticate
        if not creds or not creds.valid:
            error_msg = f"""Gmail authentication required!

Please authenticate Gmail first:
1. Run this command in a separate terminal:
   python mcp_server_gmail.py

2. A browser will open - sign in and authorize

3. Then run your agent again

Token file location: {TOKEN_FILE}"""
            return None, None, error_msg
    
    try:
        service = build('gmail', 'v1', credentials=creds)
        # Get user's email from profile
        try:
            profile = service.users().getProfile(userId='me').execute()
            user_email = profile.get('emailAddress', '')
        except Exception as e:
            # Don't print in stdio mode - it breaks JSON-RPC
            user_email = os.getenv('USER_EMAIL', '')
        return service, user_email, None
    except Exception as e:
        return None, None, f"Error building Gmail service: {str(e)}"

@mcp.tool()
def send_email(input: GmailSendInput) -> GmailSendOutput:
    """
    Send an email via Gmail.
    Usage: send_email|input={"me "suryaashish13@gmail.com", "subject": "Subject", "body": "Email body"}
    If 'to' is empty or "me", sends to the authenticated Gmail account.
    """
    # Don't print in stdio mode - it breaks JSON-RPC protocol
    # print(f"CALLED: send_email(input: GmailSendInput) -> GmailSendOutput")
    
    try:
        service, user_email, error = get_gmail_service()
        if error:
            error_msg = error
            # Provide helpful instructions
            if "Credentials not found" in error or "authentication required" in error.lower():
                error_msg += "\n\nTo fix: Run 'python mcp_server_gmail.py' in a separate terminal to authenticate first."
            return GmailSendOutput(
                success=False,
                message_id="",
                response=error_msg
            )
        
        if not service:
            return GmailSendOutput(
                success=False,
                message_id="",
                response="Gmail service not available. Please authenticate first by running: python mcp_server_gmail.py"
            )
        
        # Use user's email if 'to' is empty, "me", or not provided
        recipient = input.to
        if not recipient or recipient.lower() in ["me", "myself", ""]:
            recipient = user_email or os.getenv('USER_EMAIL', '')
            if not recipient:
                return GmailSendOutput(
                    success=False,
                    message_id="",
                    response="No recipient email specified. Set USER_EMAIL environment variable or provide 'to' parameter."
                )
        
        # Create message
        message = MIMEMultipart()
        message['to'] = recipient
        message['subject'] = input.subject
        message.attach(MIMEText(input.body, 'plain'))
        
        # Encode message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        
        # Send message
        send_message = service.users().messages().send(
            userId='me',
            body={'raw': raw_message}
        ).execute()
        
        result = GmailSendOutput(
            success=True,
            message_id=send_message['id'],
            response=f"Email sent successfully to {recipient}. Message ID: {send_message['id']}"
        )
        # Don't print in stdio mode - it breaks JSON-RPC protocol
        # Success info is in the response
        return result
    
    except HttpError as error:
        return GmailSendOutput(
            success=False,
            message_id="",
            response=f"Gmail API error: {str(error)}"
        )
    except Exception as e:
        return GmailSendOutput(
            success=False,
            message_id="",
            response=f"Error sending email: {str(e)}"
        )

if __name__ == "__main__":
    # Don't print to stdout in stdio mode - it breaks JSON-RPC protocol
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        print("mcp_server_gmail.py starting")
        mcp.run()
    else:
        # In stdio mode, don't print anything - MCP protocol uses stdout
        mcp.run(transport="stdio")

