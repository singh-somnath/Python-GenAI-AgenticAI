"""Run the local FastAPI application and expose health and chat routes."""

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
    """Create the shared RAG service when the API starts and keep it on app state."""
    app.state.rag = RagService()
    yield


app = FastAPI(title="Knowledge Desk API", lifespan=lifespan)


class ConversationTurn(BaseModel):
    """Represent one completed prior turn supplied by the browser."""

    question: str = Field(max_length=4_000)
    answer: str = Field(max_length=16_000)


class ChatRequest(BaseModel):
    """Validate a chat question and the recent turns for its conversation."""

    conversation_id: UUID
    question: str = Field(min_length=1, max_length=4_000)
    history: list[ConversationTurn] = Field(
        default_factory=list,
        max_length=settings.max_history_turns,
    )


@app.get("/api/health")
def health():
    """Report that the API process is ready to receive chat requests."""
    return {
        "status": "ready",
        "max_history_turns": settings.max_history_turns,
    }


@app.post("/api/chat")
def chat(request: ChatRequest, response: Response):
    """Submit a question to the RAG service and return its answer and sources."""
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Please enter a question.")
    request_id = uuid4().hex
    response.headers["X-Request-ID"] = request_id
    try:
        history = [turn.model_dump() for turn in request.history]
        return app.state.rag.ask(question, history=history)
    except Exception as error:
        # Provider and document errors can contain sensitive details.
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


