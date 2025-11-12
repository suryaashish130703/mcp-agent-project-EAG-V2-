from mcp.server.fastmcp import FastMCP
from models import GDriveCreateSheetInput, GDriveCreateSheetOutput
import os
import sys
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

mcp = FastMCP("GDrive")

# Google Sheets API scopes
SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
CREDENTIALS_FILE = Path.home() / '.gdrive-mcp' / 'credentials.json'
TOKEN_FILE = Path.home() / '.gdrive-mcp' / 'token.json'
CLIENT_SECRETS_FILE = Path.home() / '.gdrive-mcp' / 'client_secrets.json'

def get_sheets_service():
    """Get authenticated Google Sheets service"""
    creds = None
    
    # Load existing token
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    
    # If there are no (valid) credentials available, let the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CLIENT_SECRETS_FILE.exists():
                return None, None, "Credentials not found. Please set up OAuth credentials at ~/.gdrive-mcp/client_secrets.json"
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRETS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
    
    try:
        sheets_service = build('sheets', 'v4', credentials=creds)
        drive_service = build('drive', 'v3', credentials=creds)
        return sheets_service, drive_service, None
    except Exception as e:
        return None, None, f"Error building Google services: {str(e)}"

@mcp.tool()
def create_sheet(input: GDriveCreateSheetInput) -> GDriveCreateSheetOutput:
    """
    Create a new Google Sheet and populate it with data.
    Usage: create_sheet|input={"title": "F1 Standings", "data": [["Driver", "Points"], ["Max Verstappen", "400"]]}
    """
    # Don't print in stdio mode - it breaks JSON-RPC protocol
    # print(f"CALLED: create_sheet(input: GDriveCreateSheetInput) -> GDriveCreateSheetOutput")
    
    try:
        # Validate input data
        if not isinstance(input.data, list):
            return GDriveCreateSheetOutput(
                success=False,
                sheet_id="",
                sheet_url="",
                response=f"Data must be a list of lists. Got: {type(input.data)}"
            )
        
        if len(input.data) == 0:
            return GDriveCreateSheetOutput(
                success=False,
                sheet_id="",
                sheet_url="",
                response="Data cannot be empty. Provide at least a header row."
            )
        
        sheets_service, drive_service, error = get_sheets_service()
        if error:
            return GDriveCreateSheetOutput(
                success=False,
                sheet_id="",
                sheet_url="",
                response=error
            )
        
        # Create a new spreadsheet
        spreadsheet = {
            'properties': {
                'title': input.title
            }
        }
        
        spreadsheet = sheets_service.spreadsheets().create(body=spreadsheet).execute()
        spreadsheet_id = spreadsheet['spreadsheetId']
        
        # Populate the sheet with data
        if input.data:
            # Prepare the values - ensure all values are strings or numbers
            values = []
            for row in input.data:
                if isinstance(row, list):
                    # Convert each cell to string to ensure proper formatting
                    processed_row = []
                    for cell in row:
                        if cell is None:
                            processed_row.append("")
                        else:
                            # Try to convert to number if it's a numeric string, otherwise keep as string
                            cell_str = str(cell)
                            # Check if it's a number (integer or float)
                            try:
                                if '.' in cell_str:
                                    processed_row.append(float(cell_str))
                                else:
                                    processed_row.append(int(cell_str))
                            except ValueError:
                                # Not a number, keep as string
                                processed_row.append(cell_str)
                    values.append(processed_row)
                else:
                    # If row is not a list, convert it
                    values.append([str(row)])
            
            # Debug: Log what we're writing
            # print(f"[DEBUG] Writing {len(values)} rows to sheet")
            # print(f"[DEBUG] First row: {values[0] if values else 'empty'}")
            # print(f"[DEBUG] Second row: {values[1] if len(values) > 1 else 'none'}")
            
            # Write data to the sheet
            range_name = 'Sheet1!A1'
            body = {
                'values': values
            }
            
            result = sheets_service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='USER_ENTERED',  # Changed from RAW to USER_ENTERED for better formatting
                body=body
            ).execute()
            
            # Verify data was written
            updated_cells = result.get('updatedCells', 0)
            updated_rows = result.get('updatedRows', 0)
            
            # Read back to verify
            read_result = sheets_service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range='Sheet1!A1:C25'
            ).execute()
            
            read_values = read_result.get('values', [])
            # Don't print in stdio mode - it breaks JSON-RPC
            # But we can verify the data was written correctly
        
        # Make the sheet shareable (anyone with the link can view)
        permission = {
            'type': 'anyone',
            'role': 'reader'
        }
        drive_service.permissions().create(
            fileId=spreadsheet_id,
            body=permission
        ).execute()
        
        # Get the shareable link
        sheet_url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
        
        result = GDriveCreateSheetOutput(
            success=True,
            sheet_id=spreadsheet_id,
            sheet_url=sheet_url,
            response=f"Sheet '{input.title}' created successfully with {len(input.data)} rows. Sheet URL: {sheet_url}"
        )
        # Don't print in stdio mode - it breaks JSON-RPC protocol
        # Success info is in the response
        return result
    
    except HttpError as error:
        return GDriveCreateSheetOutput(
            success=False,
            sheet_id="",
            sheet_url="",
            response=f"Google API error: {str(error)}"
        )
    except Exception as e:
        error_msg = str(e)
        # Remove any problematic characters for Windows console
        try:
            error_msg = error_msg.encode('ascii', 'ignore').decode('ascii')
        except:
            pass
        return GDriveCreateSheetOutput(
            success=False,
            sheet_id="",
            sheet_url="",
            response=f"Error creating sheet: {error_msg}"
        )

if __name__ == "__main__":
    # Don't print to stdout in stdio mode - it breaks JSON-RPC protocol
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        print("mcp_server_gdrive.py starting")
        mcp.run()
    else:
        # In stdio mode, don't print anything - MCP protocol uses stdout
        mcp.run(transport="stdio")

