"""Validated, process-wide configuration for the RAG backend."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Application settings, overridable with environment variables."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_prefix="RAG_",
        extra="ignore",
    )

    openai_api_key: SecretStr | None = Field(default=None, validation_alias="OPENAI_API_KEY")

    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    nli_model: str = "cross-encoder/nli-MiniLM2-L6-H768"
    model_device: str = "cpu"
    inference_batch_size: int = Field(default=32, gt=0)

    chunk_size: int = Field(default=500, gt=0)
    chunk_overlap: int = Field(default=100, ge=0)
    min_chunk_chars: int = Field(default=40, ge=0)
    use_token_chunking: bool = True
    tiktoken_encoding: str = "cl100k_base"

    bm25_candidate_count: int = Field(default=10, gt=0)
    vector_candidate_count: int = Field(default=10, gt=0)
    rrf_k: int = Field(default=60, gt=0)
    candidates_to_rerank: int = Field(default=10, gt=0)
    final_context_chunks: int = Field(default=5, gt=0)
    citation_entailment_threshold: float = Field(default=0.75, ge=0, le=1)

    recent_messages: int = Field(default=4, gt=0)
    max_history_turns: int = Field(default=8, gt=0, le=50)

    data_dir: Path = PROJECT_ROOT / "data"
    faiss_store: Path = PROJECT_ROOT / "store" / "vectorDbFaissOpenAI"

    @model_validator(mode="after")
    def validate_chunk_sizes(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and validate settings once for the lifetime of this process."""
    return Settings()
