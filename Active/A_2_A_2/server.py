from fastapi import FastAPI
from pydantic import BaseModel
from interpreter import interpreter

app = FastAPI()

class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    interpreter.auto_run = True
    messages = interpreter.chat(req.message)
    return {"output": messages[-1].content}
