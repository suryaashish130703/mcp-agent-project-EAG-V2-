"""
Telegram MCP Server with SSE (Server-Sent Events) transport
This server receives messages from Telegram and exposes them via MCP tools
"""
from mcp.server.fastmcp import FastMCP
from models import TelegramMessageInput, TelegramMessageOutput, TelegramReceiveOutput
import os
import sys
import json
import asyncio
from pathlib import Path
from typing import Optional
from datetime import datetime
import queue
import threading

# Telegram Bot API - using requests for simplicity
try:
    import requests
except ImportError:
    print("Warning: requests not installed. Install with: pip install requests")
    sys.exit(1)

mcp = FastMCP("Telegram")

# Global message queue for incoming Telegram messages
message_queue = queue.Queue()
latest_message: Optional[dict] = None

# Telegram bot configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def get_telegram_updates(offset: int = None):
    """Poll Telegram for updates"""
    if not TELEGRAM_BOT_TOKEN:
        return []
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    params = {"timeout": 10}
    if offset:
        params["offset"] = offset
    
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        if data.get("ok") and data.get("result"):
            updates = data["result"]
            return updates
        return []
    except Exception as e:
        print(f"Error getting Telegram updates: {e}")
        return []

def poll_telegram_messages():
    """Poll Telegram for messages in a separate thread"""
    global latest_message
    import time
    last_update_id = 0
    
    while True:
        try:
            updates = get_telegram_updates(offset=last_update_id + 1 if last_update_id > 0 else None)
            for update in updates:
                update_id = update.get("update_id", 0)
                if update_id >= last_update_id:
                    last_update_id = update_id + 1  # Next offset should be update_id + 1
                    
                    if "message" in update:
                        msg = update["message"]
                        message_data = {
                            "message": msg.get("text", ""),
                            "chat_id": str(msg.get("chat", {}).get("id", "")),
                            "timestamp": datetime.now().isoformat(),
                            "message_id": str(msg.get("message_id", ""))
                        }
                        latest_message = message_data
                        message_queue.put(message_data)
                        print(f"Received Telegram message: {message_data['message']}")
            
            time.sleep(2)  # Poll every 2 seconds
        except Exception as e:
            print(f"Error in Telegram polling: {e}")
            time.sleep(5)

def start_telegram_polling():
    """Start polling Telegram in a separate thread"""
    if not TELEGRAM_BOT_TOKEN:
        print("Warning: TELEGRAM_BOT_TOKEN not set. Telegram polling will not start.")
        return
    
    bot_thread = threading.Thread(target=poll_telegram_messages, daemon=True)
    bot_thread.start()
    print("Telegram polling started...")

@mcp.tool()
def send_telegram_message(input: TelegramMessageInput) -> TelegramMessageOutput:
    """
    Send a message via Telegram.
    Usage: send_telegram_message|input={"chat_id": "123456789", "message": "Hello!"}
    """
    print(f"CALLED: send_telegram_message(input: TelegramMessageInput) -> TelegramMessageOutput")
    
    try:
        if not TELEGRAM_BOT_TOKEN:
            return TelegramMessageOutput(
                success=False,
                message_id="",
                response="TELEGRAM_BOT_TOKEN not configured"
            )
        
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": input.chat_id,
            "text": input.message
        }
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        result = response.json()
        
        return TelegramMessageOutput(
            success=result.get("ok", False),
            message_id=str(result.get("result", {}).get("message_id", "")),
            response="Message sent successfully" if result.get("ok") else "Failed to send message"
        )
    
    except Exception as e:
        return TelegramMessageOutput(
            success=False,
            message_id="",
            response=f"Error sending message: {str(e)}"
        )

@mcp.tool()
def receive_telegram_message() -> TelegramReceiveOutput:
    """
    Get the latest received Telegram message.
    Usage: receive_telegram_message
    """
    print(f"CALLED: receive_telegram_message() -> TelegramReceiveOutput")
    
    global latest_message
    
    if latest_message:
        return TelegramReceiveOutput(
            message=latest_message["message"],
            chat_id=latest_message["chat_id"],
            timestamp=latest_message["timestamp"]
        )
    else:
        # Try to get from queue if available
        try:
            msg = message_queue.get_nowait()
            latest_message = msg
            return TelegramReceiveOutput(
                message=msg["message"],
                chat_id=msg["chat_id"],
                timestamp=msg["timestamp"]
            )
        except queue.Empty:
            return TelegramReceiveOutput(
                message="",
                chat_id="",
                timestamp=""
            )

# Start the Telegram polling when the server starts
if __name__ == "__main__":
    print("mcp_server_telegram_sse.py starting")
    print("Starting Telegram polling...")
    start_telegram_polling()
    
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        mcp.run()
    elif len(sys.argv) > 1 and sys.argv[1] == "sse":
        # Run with SSE transport - using uvicorn for SSE support
        try:
            import uvicorn
            from mcp.server.sse import SseServerTransport
            from mcp.server import Server
            
            # Create SSE server
            server = Server("Telegram")
            # Register tools
            server.list_tools = lambda: mcp.list_tools()
            server.call_tool = lambda name, args: mcp.call_tool(name, args)
            
            transport = SseServerTransport("/messages")
            # This is a simplified approach - actual SSE implementation may vary
            print("SSE server mode - use stdio for now or implement proper SSE handler")
            mcp.run(transport="stdio")
        except ImportError:
            print("SSE transport not fully supported, falling back to stdio")
            mcp.run(transport="stdio")
    else:
        mcp.run(transport="stdio")
        print("\nShutting down...")

