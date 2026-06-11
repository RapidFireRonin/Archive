import asyncio
import json
import os
import asyncio
from typing import Dict, Any, List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv
import uvicorn
from pathlib import Path
import logging

# Import our agent components
from main import create_agent_with_memory, code_executor, conversation_memory, terminal_tool

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

app = FastAPI(title="BROWSEE Web UI", description="Web interface for BROWSEE AI Agent")

# Create directories if they don't exist
Path("static").mkdir(exist_ok=True)
Path("templates").mkdir(exist_ok=True)

# Setup templates
templates = Jinja2Templates(directory="templates")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

class ChatMessage(BaseModel):
    message: str
    type: str = "user"  # user or assistant
    timestamp: str = ""

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"Client connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"Client disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def get_homepage(request: Request):
    """Serve the main chat interface"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "BROWSEE Web UI"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time chat"""
    await manager.connect(websocket)
    
    # Send welcome message
    welcome_msg = {
        "type": "assistant",
        "message": "🤖 **BROWSEE** is ready! I can help you browse the web, execute Python code, and more. What would you like to do?",
        "timestamp": ""
    }
    await manager.send_personal_message(json.dumps(welcome_msg), websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_message = message_data.get("message", "")
            
            if not user_message.strip():
                continue
            
            logger.info(f"Received message: {user_message[:100]}...")
            
            # Send typing indicator
            typing_msg = {
                "type": "typing",
                "message": "BROWSEE is thinking...",
                "timestamp": ""
            }
            await manager.send_personal_message(json.dumps(typing_msg), websocket)
            
            # Handle special memory commands
            if user_message.lower() == '/memory':
                history = conversation_memory.get_full_history()
                if history:
                    memory_summary = f"📚 **Memory Status**\n\n"
                    memory_summary += f"Total interactions: {len(history)}\n\n"
                    memory_summary += "Recent conversations:\n"
                    for i, interaction in enumerate(history[-3:], 1):
                        timestamp = interaction['timestamp'][:16].replace('T', ' ')
                        user_input = interaction['user_input'][:50] + "..." if len(interaction['user_input']) > 50 else interaction['user_input']
                        memory_summary += f"{i}. [{timestamp}] {user_input}\n"
                else:
                    memory_summary = "📚 No conversation history yet."
                
                memory_msg = {
                    "type": "assistant",
                    "message": memory_summary,
                    "timestamp": asyncio.get_event_loop().time()
                }
                await manager.send_personal_message(json.dumps(memory_msg), websocket)
                continue
            
            if user_message.lower() == '/clear memory':
                conversation_memory.clear_history()
                clear_msg = {
                    "type": "assistant",
                    "message": "🧹 **Memory cleared!** Starting fresh conversation.",
                    "timestamp": asyncio.get_event_loop().time()
                }
                await manager.send_personal_message(json.dumps(clear_msg), websocket)
                continue
            
            try:
                # Create agent with updated memory context
                agent = create_agent_with_memory()
                
                # Process with AI agent
                result = await agent.run(user_message)
                
                # Store interaction in memory
                conversation_memory.add_interaction(
                    user_input=user_message,
                    agent_response=result.data,
                    tools_used=[]  # Simplified for web interface
                )
                
                # Send response with memory count
                memory_count = len(conversation_memory.get_full_history())
                response_msg = {
                    "type": "assistant",
                    "message": result.data,
                    "memory_count": memory_count,
                    "timestamp": asyncio.get_event_loop().time()
                }
                await manager.send_personal_message(json.dumps(response_msg), websocket)
                logger.info(f"Sent response: {str(result.data)[:100]}... (Memory: {memory_count} interactions)")
                
            except Exception as e:
                logger.error(f"Error processing request: {e}")
                
                # Store failed interaction in memory
                conversation_memory.add_interaction(
                    user_input=user_message,
                    agent_response=f"Error: {str(e)}",
                    tools_used=[]
                )
                
                error_msg = {
                    "type": "error",
                    "message": f"❌ Error: {str(e)}",
                    "timestamp": asyncio.get_event_loop().time()
                }
                await manager.send_personal_message(json.dumps(error_msg), websocket)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
    finally:
        # Clean up (no browser cleanup needed with built-in tools)
        pass

if __name__ == "__main__":
    print("🚀 Starting BROWSEE Web UI...")
    print("📱 Open your browser to: http://localhost:8000")
    uvicorn.run("web_server:app", host="0.0.0.0", port=8000, reload=True)