"""HTTP endpoints for the single-user React chat."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.rag_service import RagService


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.rag = RagService()
    yield


app = FastAPI(title="Local Document Assistant", lifespan=lifespan)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)


@app.get("/api/history")
def get_history():
    return app.state.rag.history


@app.post("/api/chat")
def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Please enter a question.")
    try:
        return app.state.rag.ask(question)
    except Exception:
        # Provider and document errors can contain sensitive details.
        raise HTTPException(status_code=500, detail="The answer could not be generated.")


@app.post("/api/reset")
def reset():
    app.state.rag.reset()
    return {"message": "Conversation cleared."}
