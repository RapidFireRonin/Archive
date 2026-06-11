from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import openai
import os
import json
from typing import Dict, List
import asyncio
from pydantic import BaseModel

app = FastAPI(title="Bloom's Taxonomy Learning App")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# OpenAI client
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    print("WARNING: OPENAI_API_KEY not found in environment variables")
    print("Content generation will fail. Please set your OpenAI API key.")
    openai_client = None
else:
    openai_client = openai.AsyncOpenAI(api_key=api_key)

# Store active WebSocket connections
active_connections: Dict[str, WebSocket] = {}

class UserProfile(BaseModel):
    topic: str
    learning_objectives: str
    target_audience: str
    time_constraint: str
    learning_style: str
    current_level: str = "remember"

class ChatMessage(BaseModel):
    message: str
    context: str = ""

# Bloom's Taxonomy levels and their prompts
BLOOM_PROMPTS = {
    "remember": """
    Generate learning content for the REMEMBER level of Bloom's Taxonomy.
    Create HTML cards with:
    - Key terms and definitions
    - Flashcard-style Q&A
    - Simple recall exercises
    - Visual memory aids
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """,
    
    "understand": """
    Generate learning content for the UNDERSTAND level of Bloom's Taxonomy.
    Create HTML cards with:
    - Explanations in own words
    - Comparison tables
    - Summary exercises
    - Concept mapping activities
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """,
    
    "apply": """
    Generate learning content for the APPLY level of Bloom's Taxonomy.
    Create HTML cards with:
    - Problem-solving scenarios
    - Case studies
    - Practical exercises
    - Real-world applications
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """,
    
    "analyze": """
    Generate learning content for the ANALYZE level of Bloom's Taxonomy.
    Create HTML cards with:
    - Breakdown exercises
    - Pattern recognition
    - Relationship analysis
    - Component identification
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """,
    
    "evaluate": """
    Generate learning content for the EVALUATE level of Bloom's Taxonomy.
    Create HTML cards with:
    - Critical thinking questions
    - Judgment exercises
    - Criteria-based evaluations
    - Argument analysis
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """,
    
    "create": """
    Generate learning content for the CREATE level of Bloom's Taxonomy.
    Create HTML cards with:
    - Synthesis projects
    - Original work generation
    - Design challenges
    - Innovation exercises
    
    Topic: {topic}
    Audience: {audience}
    Style: {style}
    """
}

# Store user profiles (in-memory for demo - use database in production)
user_profiles: Dict[str, UserProfile] = {}

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("learning_dashboard.html", {"request": request})

@app.post("/api/set-profile")
async def set_profile(profile: UserProfile):
    print(f"Received profile: {profile.dict()}")
    # Store user profile in memory (use session/database in production)
    # For now, we'll just return success
    return {"status": "success", "profile": profile.dict()}

@app.get("/api/get-profile")
async def get_profile():
    print("Get profile endpoint called")
    # This is a simplified version - in production, use proper session management
    # For demo purposes, return a default profile or redirect to home
    return {"error": "No profile found"}

@app.post("/api/generate-content")
async def generate_content(request: Request):
    try:
        data = await request.json()
        print(f"Received generate-content request: {data}")
        profile = UserProfile(**data)
        level = data.get('current_level', 'remember')
        
        print(f"Generating content for level: {level}")
        print(f"Profile: {profile.dict()}")
        
        if level not in BLOOM_PROMPTS:
            return {"error": "Invalid Bloom's level"}
        
        # Check if OpenAI client is available
        if not openai_client:
            print("OpenAI client not available - returning sample content")
            return {
                "content": f"<div class='card'><h3>Sample {level.title()} Content</h3><p>This is sample content for {level} level learning. In production, this would be generated by OpenAI with your API key.</p><div class='exercise'><h4>Practice Exercise</h4><p>Here's a sample exercise related to {profile.topic} for {profile.target_audience} learners.</p></div></div>",
                "level": level
            }
        
        prompt = BLOOM_PROMPTS[level].format(
            topic=profile.topic,
            audience=profile.target_audience,
            style=profile.learning_style
        )
        
        print(f"Generated prompt: {prompt[:100]}...")  # First 100 chars
        
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are an expert educational content creator. Generate engaging HTML content cards with CSS styling for learning activities."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.7
        )
        
        content = response.choices[0].message.content
        print(f"Generated content length: {len(content)} characters")
        return {"content": content, "level": level}
    
    except Exception as e:
        print(f"Error generating content: {str(e)}")
        return {"error": str(e)}

@app.websocket("/ws/chat/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    active_connections[client_id] = websocket
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Generate AI response
            response = await generate_chat_response(
                message_data["message"],
                message_data.get("context", "")
            )
            
            await websocket.send_text(json.dumps({
                "type": "ai_response",
                "message": response
            }))
    
    except WebSocketDisconnect:
        del active_connections[client_id]
    except Exception as e:
        print(f"WebSocket error: {e}")

async def generate_chat_response(message: str, context: str) -> str:
    try:
        if not openai_client:
            return "I'm currently running in demo mode without an OpenAI API key. In production, I would provide helpful learning assistance based on your question about Bloom's Taxonomy and educational content."
        
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful learning assistant. Help the user understand concepts and guide them through their learning journey using Bloom's Taxonomy approach."},
                {"role": "user", "content": f"Context: {context}\n\nUser question: {message}"}
            ],
            max_tokens=1000,
            temperature=0.7
        )
        
        return response.choices[0].message.content
    
    except Exception as e:
        return f"Sorry, I encountered an error: {str(e)}"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)