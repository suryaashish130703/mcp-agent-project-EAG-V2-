# MCP Agent with Telegram, Gmail, and Google Drive Integration

An AI agent that uses Model Context Protocol (MCP) servers to interact with Telegram, Gmail, and Google Drive. The agent can receive messages from Telegram, search for information, create Google Sheets, and send emails via Gmail.

## 🚨 **CRITICAL: MCP SSE Server File**

**The MCP SSE Server file is located at:**
- **File:** [`mcp_server_telegram_sse_server.py`](mcp_server_telegram_sse_server.py)
- **GitHub Link:** `https://github.com/suryaashish130703/mcp-agent-project-EAG-V2-/blob/main/mcp_server_telegram_sse_server.py`

This file implements the MCP protocol over Server-Sent Events (SSE) transport, as required by the assignment.

## Features

- **Telegram Integration**: Receive and send messages via Telegram Bot API
- **Gmail Integration**: Send emails via Gmail API
- **Google Drive/Sheets Integration**: Create and manage Google Sheets
- **MCP SSE Server**: Implements MCP protocol over Server-Sent Events
- **Multi-step Workflow**: Agent can perform complex multi-step tasks

## Project Structure

```
S8 Share/
├── agent.py                          # Main agent entry point
├── mcp_server_telegram_sse_server.py # ⭐ MCP SSE Server (REQUIRED)
├── mcp_server_telegram_sse.py        # Telegram stdio MCP server
├── mcp_server_gmail.py               # Gmail MCP server
├── mcp_server_gdrive.py              # Google Drive/Sheets MCP server
├── mcp_server_1.py                  # Math MCP server
├── mcp_server_2.py                  # Documents MCP server
├── mcp_server_3.py                  # Web search MCP server
├── models.py                         # Pydantic models for tool I/O
├── core/                             # Core agent logic
│   ├── context.py
│   ├── loop.py
│   ├── session.py
│   └── strategy.py
├── modules/                          # Agent modules
│   ├── action.py
│   ├── decision.py
│   ├── memory.py
│   ├── model_manager.py
│   ├── perception.py
│   └── tools.py
└── config/                           # Configuration files
    ├── models.json
    └── profiles.yaml
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Set the following environment variables:

```bash
# Telegram
export TELEGRAM_BOT_TOKEN="your_bot_token"
export TELEGRAM_CHAT_ID="your_chat_id"

# Optional: Gemini API (falls back to Ollama if not set)
export GEMINI_API_KEY="your_gemini_api_key"
```

### 3. Set Up Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable:
   - Gmail API
   - Google Drive API
   - Google Sheets API
3. Create OAuth 2.0 credentials (Desktop app)
4. Download `client_secrets.json`
5. Place it in:
   - `~/.gmail-mcp/client_secrets.json` (for Gmail)
   - `~/.gdrive-mcp/client_secrets.json` (for Drive)
6. Run authentication:
   ```bash
   python auth_gmail.py
   python auth_gdrive.py
   ```

## Usage

### Run the Agent

```bash
python agent.py
```

### Example Workflow

1. Send a message to your Telegram bot: "Find the Current Point Standings of F1 Racers"
2. The agent will:
   - Receive the message from Telegram
   - Search for F1 standings
   - Create a Google Sheet with the data
   - Send an email with the sheet link

### Run MCP SSE Server

To run the MCP SSE server with SSE transport:

```bash
python mcp_server_telegram_sse_server.py sse
```

The server will start on `http://localhost:8000` with SSE endpoint at `/sse`.

## MCP Servers

This project includes the following MCP servers:

1. **mcp_server_telegram_sse_server.py** - ⭐ **MCP SSE Server** (Server-Sent Events transport)
2. **mcp_server_telegram_sse.py** - Telegram stdio MCP server
3. **mcp_server_gmail.py** - Gmail MCP server
4. **mcp_server_gdrive.py** - Google Drive/Sheets MCP server
5. **mcp_server_1.py** - Math operations
6. **mcp_server_2.py** - Document processing
7. **mcp_server_3.py** - Web search

## Configuration

Edit `config/profiles.yaml` to configure:
- Agent strategy and max steps
- Memory settings
- LLM preferences
- MCP server configurations

## Requirements

- Python 3.11+
- See `requirements.txt` for dependencies

## License

[Your License Here]

## Author

[Your Name]

