# Setup Guide

## Quick Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Telegram

1. Create a bot via [@BotFather](https://t.me/BotFather)
2. Get your bot token and chat ID
3. Set environment variables:
   ```bash
   export TELEGRAM_BOT_TOKEN="your_token"
   export TELEGRAM_CHAT_ID="your_chat_id"
   ```

### 3. Configure Google APIs

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable: Gmail API, Google Drive API, Google Sheets API
3. Create OAuth 2.0 credentials (Desktop app)
4. Download `client_secrets.json`
5. Place in:
   - `~/.gmail-mcp/client_secrets.json`
   - `~/.gdrive-mcp/client_secrets.json`
6. Authenticate:
   ```bash
   python auth_gmail.py
   python auth_gdrive.py
   ```

### 4. Run the Agent

```bash
python agent.py
```

## MCP SSE Server

The MCP SSE Server file is: **`mcp_server_telegram_sse_server.py`**

To run with SSE transport:
```bash
python mcp_server_telegram_sse_server.py sse
```

