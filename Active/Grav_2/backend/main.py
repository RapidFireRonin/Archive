import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import openai
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
CONTEXT_FILE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "context.txt"))
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    print("Warning: OPENAI_API_KEY not found in environment variables.")

client = openai.OpenAI(api_key=API_KEY)

class ChatRequest(BaseModel):
    message: str

class ContextUpdate(BaseModel):
    content: str

def get_context():
    try:
        with open(CONTEXT_FILE_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "You are a helpful assistant."

@app.get("/context")
async def read_context():
    return {"content": get_context()}

@app.post("/context")
async def update_context(update: ContextUpdate):
    try:
        with open(CONTEXT_FILE_PATH, "w", encoding="utf-8") as f:
            f.write(update.content)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/open-context")
async def open_context_file():
    try:
        os.startfile(CONTEXT_FILE_PATH)
        return {"status": "opened"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    context = get_context()
    
    messages = [
        {"role": "system", "content": context},
        {"role": "user", "content": request.message}
    ]

    async def event_generator():
        try:
            stream = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                stream=True
            )
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"Error: {str(e)}"

    return StreamingResponse(event_generator(), media_type="text/plain")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
