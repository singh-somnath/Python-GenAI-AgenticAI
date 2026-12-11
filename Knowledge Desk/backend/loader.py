"""Load TXT and PDF files into document chunks for retrieval.

load_document_chunks scans a data directory and chooses a parser by file
extension. Text is normalized before RecursiveCharacterTextSplitter creates
overlapping chunks. Source metadata, page numbers where available, chunk IDs,
and size counts are attached so later stages can retrieve and cite chunks.

Unsupported or unreadable files are skipped. The result is a list of
LangChain Documents ready for the BM25 and FAISS retrievers.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# These patterns clean extracted text while keeping paragraph breaks.
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_INLINE_SPACES = re.compile(r"[^\S\n]+")
_MULTI_BLANK_LINES = re.compile(r"\n{3,}")
_HYPHEN_LINE_BREAK = re.compile(r"(?<=\w)-\n(?=\w)")


@dataclass(frozen=True)
class ChunkingConfig:
    """Chunk size, overlap, and minimum length used during ingestion."""

    chunk_size: int = settings.chunk_size
    chunk_overlap: int = settings.chunk_overlap
    min_chunk_chars: int = settings.min_chunk_chars
    use_token_chunking: bool = settings.use_token_chunking
    tiktoken_encoding: str = settings.tiktoken_encoding

    def __post_init__(self) -> None:
        """Reject overlap values that would make chunking invalid."""
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")


# --------------------------------------------------------------------------- #
# Text cleaning
# --------------------------------------------------------------------------- #


def count_tokens(text: str) -> int:
    """Token count, falling back to word count when tiktoken is unavailable."""
    try:
        import tiktoken

        return len(tiktoken.get_encoding(settings.tiktoken_encoding).encode(text))
    except Exception:  # noqa: BLE001
        return len(text.split())


def normalize_text(text: str) -> str:
    """Standardize Unicode and whitespace before splitting text into chunks."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00ad", "").replace("\u200b", "")
    text = _HYPHEN_LINE_BREAK.sub("", text)
    text = _CONTROL_CHARS.sub(" ", text)
    text = _INLINE_SPACES.sub(" ", text.replace("\t", " "))
    text = "\n".join(line.strip() for line in text.split("\n"))
    return _MULTI_BLANK_LINES.sub("\n\n", text).strip()


# --------------------------------------------------------------------------- #
# Parsers - one function per file type
# --------------------------------------------------------------------------- #


def load_text_file(path: Path) -> list[Document]:
    """Load a TXT file, detecting its encoding if UTF-8 fails."""
    return TextLoader(str(path), encoding="utf-8", autodetect_encoding=True).load()


def load_pdf_file(path: Path) -> list[Document]:
    """Load one Document per PDF page."""
    return PyPDFLoader(str(path), mode="page").load()


# Only these file extensions are accepted by load_document_chunks.
PARSERS: dict[str, Callable[[Path], list[Document]]] = {
    ".txt": load_text_file,
    ".pdf": load_pdf_file,
}


# --------------------------------------------------------------------------- #
# Chunking
# --------------------------------------------------------------------------- #


def split_chunks(
    documents: list[Document],
    config: ChunkingConfig,
) -> list[Document]:
    """Split documents with overlap so related text stays together."""
    # Try larger boundaries first; fall back to individual characters if needed.
    separators = ["\n\n", "\n", ". ", " ", ""]
    if config.use_token_chunking:
        splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
            encoding_name=config.tiktoken_encoding,
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=separators,
            add_start_index=True,
        )
    else:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=separators,
            add_start_index=True,
        )

    return splitter.split_documents(documents)


# --------------------------------------------------------------------------- #
# Metadata
# --------------------------------------------------------------------------- #


def get_file_metadata(path: Path) -> dict:
    """Collect source details and a content hash for every chunk's metadata."""
    stat = path.stat()
    return {
        "source": str(path),
        "file_path": str(path.resolve()),
        "file_name": path.name,
        "file_ext": path.suffix.lower(),
        "file_size_bytes": stat.st_size,
        "file_hash": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
        "doc_type": path.suffix.lower().lstrip("."),
        "title": re.sub(r"\s+", " ", re.sub(r"[_\-.]+", " ", path.stem)).strip(),
        "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(
            timespec="seconds"
        ),
        "loaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def enrich_chunks(chunks: list[Document], config: ChunkingConfig) -> list[Document]:
    """Add chunk IDs and sizes, then drop small split-off fragments."""
    # Count chunks per loaded document before assigning sequence numbers.
    per_doc_total = Counter(chunk.metadata["docID"] for chunk in chunks)
    per_doc_seen: Counter[int] = Counter()
    kept: list[Document] = []

    for chunk in chunks:
        content = chunk.page_content.strip()
        doc_id = chunk.metadata["docID"]
        # a document that never split yields one chunk - keep it even if short
        if len(content) < config.min_chunk_chars and per_doc_total[doc_id] > 1:
            continue

        per_doc_seen[doc_id] += 1
        chunk.page_content = content
        chunk.metadata["chunkID"] = f"{doc_id}_{per_doc_seen[doc_id]}"
        chunk.metadata["chunk_index"] = per_doc_seen[doc_id]
        chunk.metadata["chunk_count"] = per_doc_total[doc_id]
        chunk.metadata["chunk_seq"] = len(kept) + 1
        chunk.metadata["char_count"] = len(content)
        chunk.metadata["token_count"] = count_tokens(content)
        kept.append(chunk)

    return kept


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #


def load_document_chunks(
    data_dir: str | Path | None = None,
    config: ChunkingConfig | None = None,
) -> list[Document]:
    """Load TXT and PDF files, clean them, and return searchable chunks."""
    config = config or ChunkingConfig()
    root = Path(data_dir) if data_dir is not None else settings.data_dir
    if not root.is_dir():
        raise FileNotFoundError(f"data directory not found: {root}")

    # Sort files so document IDs remain predictable across runs.
    files = sorted(
        p for p in root.iterdir() if p.is_file() and not p.name.startswith(".")
    )
    chunks: list[Document] = []
    doc_id = 0

    for path in files:
        parser = PARSERS.get(path.suffix.lower())
        if parser is None:
            logger.warning("Skipping unsupported file: %s", path)
            continue

        try:
            documents = []
            for doc in parser(path):
                doc.page_content = normalize_text(doc.page_content)
                if doc.page_content:
                    documents.append(doc)
        except Exception:  # noqa: BLE001 - one broken file must not stop ingestion
            logger.exception("Failed to load %s", path)
            continue

        if not documents:
            logger.warning("No usable content in %s", path)
            continue

        # Attach source details before splitting so every chunk inherits them.
        info = get_file_metadata(path)
        for doc in documents:
            doc_id += 1
            doc.metadata.update(info)
            doc.metadata["docID"] = doc_id
            if isinstance(doc.metadata.get("page"), int):
                doc.metadata["page_number"] = doc.metadata["page"] + 1

        chunks.extend(split_chunks(documents, config))

    # Add chunk IDs used later by retrieval and citations.
    enriched = enrich_chunks(chunks, config)
    logger.info(
        "Ingested %d chunks from %d documents in %s", len(enriched), doc_id, root
    )
    if not enriched:
        logger.warning("No chunks produced from %s", root)
    return enriched
