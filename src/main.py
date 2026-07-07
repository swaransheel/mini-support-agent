"""
main.py – FastAPI backend exposing the support agent via a REST API.
"""

from fastapi import FastAPI
from pydantic import BaseModel

from src.agent import ask_agent

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Mini Support Agent",
    description="E-commerce support agent powered by LangChain + Gemini",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class Message(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    question: str
    history: list[Message] = None


class QueryResponse(BaseModel):
    answer: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
async def health_check():
    """Simple health-check endpoint."""
    return {"status": "ok"}


@app.post("/ask", response_model=QueryResponse)
async def ask(request: QueryRequest):
    """Send a question to the support agent and receive an answer."""
    history_dicts = None
    if request.history:
        history_dicts = [m.model_dump() for m in request.history]
    answer = ask_agent(request.question, history_dicts)
    return QueryResponse(answer=answer)
