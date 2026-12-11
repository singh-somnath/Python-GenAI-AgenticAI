import logging
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field
from agent import demo_model, openai_model, run_agent, StepLimitError

load_dotenv(Path(__file__).with_name(".env"))
MODE = os.getenv("AGENT_MODE", "demo")
if MODE not in {"demo", "openai"}:
    raise RuntimeError("AGENT_MODE must be demo or openai")
if MODE == "openai" and not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("Set OPENAI_API_KEY in backend/.env before using OpenAI mode")
client = OpenAI(timeout=30, max_retries=1) if MODE == "openai" else None
app = FastAPI(title="Agent Lab")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=6000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=20)


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": MODE}


@app.post("/api/chat")
def chat(body: ChatRequest):
    if body.messages[-1].role != "user":
        raise HTTPException(400, "Last message must be from the user")
    model = openai_model(client, os.getenv("OPENAI_MODEL", "gpt-4.1-mini")) if client else demo_model()
    try:
        return {**run_agent([m.model_dump() for m in body.messages], model), "mode": MODE}
    except StepLimitError as exc:
        raise HTTPException(422, str(exc)) from exc
    except OpenAIError as exc:
        logging.exception("Model request failed")
        raise HTTPException(502, "Model request failed. Check the backend log, API key, model access, and quota.") from exc
