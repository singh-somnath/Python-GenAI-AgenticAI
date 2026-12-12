"""Expose the local health and chat endpoints used by the React interface."""

from contextlib import asynccontextmanager
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from traceback import extract_tb
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from backend.rag_service import RagService
from backend.settings import get_settings

settings = get_settings()

# Keep operational errors in a local rotating log so the log cannot grow forever.
LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "api.log"

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not any(
    isinstance(handler, RotatingFileHandler)
    and Path(handler.baseFilename) == LOG_FILE.resolve()
    for handler in logger.handlers
):
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    logger.addHandler(file_handler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the document search pipeline once when the API starts."""
    app.state.rag = RagService()
    yield


app = FastAPI(title="Knowledge Desk API", lifespan=lifespan)


class ConversationTurn(BaseModel):
    """Limit the size of each earlier question and answer sent by the browser."""

    question: str = Field(max_length=4_000)
    answer: str = Field(max_length=16_000)


class ChatRequest(BaseModel):
    """Check each incoming question and cap how many earlier turns it may include."""

    conversation_id: UUID
    question: str = Field(min_length=1, max_length=4_000)
    history: list[ConversationTurn] = Field(
        default_factory=list,
        max_length=settings.max_history_turns,
    )


@app.get("/api/health")
def health():
    """Let the UI check that the API is running and learn its history limit."""
    return {
        "status": "ready",
        "max_history_turns": settings.max_history_turns,
    }


@app.post("/api/chat")
def chat(request: ChatRequest, response: Response):
    """Pass one browser question to the RAG service and return its answer and sources."""
    # Trim spaces here because browser input can contain whitespace but no actual question.
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Please enter a question.")
    # Link a safe error log entry to the response without logging the question text.
    request_id = uuid4().hex
    response.headers["X-Request-ID"] = request_id
    try:
        # Conversation text stays in the browser; this copy is used only for this request.
        history = [turn.model_dump() for turn in request.history]
        return app.state.rag.ask(question, history=history)
    except Exception as error:
        # Provider and document errors can contain sensitive details; do not log their messages.
        # Function names and line numbers help diagnose failures without exposing those details.
        locations = " > ".join(
            f"{frame.name}:{frame.lineno}" for frame in extract_tb(error.__traceback__)
        )
        logger.error(
            "RAG request failed request_id=%s conversation_id=%s exception_type=%s traceback=%s",
            request_id,
            request.conversation_id,
            type(error).__name__,
            locations,
        )
        raise HTTPException(
            status_code=500,
            detail="The answer could not be generated.",
            headers={"X-Request-ID": request_id},
        ) from None


