"""Turn local TXT and PDF files into clean, searchable pieces of text.

load_document_chunks scans a data directory and chooses a parser by file
extension. Text is normalized before RecursiveCharacterTextSplitter creates
overlapping chunks. Source names, page numbers where available, and chunk IDs
are attached so later stages can retrieve and cite chunks.

Unsupported or unreadable files are skipped so one bad file does not block
the rest. The result can be used by both BM25 keyword search and FAISS search.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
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
    """Controls chunk size and overlap so search has useful, readable passages."""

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


def normalize_text(text: str) -> str:
    """Clean extracted text so small PDF formatting quirks do not harm search."""
    # Standardize equivalent characters and line endings from different file formats.
    text = unicodedata.normalize("NFKC", text)
    # Remove hidden control marks, join words split by PDF line wrapping, and keep paragraphs.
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
    """Read a text file and try to detect its encoding if it is not UTF-8."""
    return TextLoader(str(path), encoding="utf-8", autodetect_encoding=True).load()


def load_pdf_file(path: Path) -> list[Document]:
    """Read a PDF page by page so citations can include the page number."""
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
    """Break long pages into overlapping passages that fit the model's context."""
    # Prefer paragraph and sentence boundaries; split smaller only when a passage is too long.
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
    """Keep the source label and a file fingerprint used to notice document changes."""
    # Read in small blocks so hashing a large file does not load a second full copy into memory.
    file_digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for block in iter(lambda: source_file.read(1024 * 1024), b""):
            file_digest.update(block)

    return {
        "source": str(path),
        "file_name": path.name,
        "file_hash": file_digest.hexdigest()[:16],
    }


def enrich_chunks(chunks: list[Document], config: ChunkingConfig) -> list[Document]:
    """Give passages stable labels and remove tiny fragments that are hard to search."""
    # Count chunks per document before discarding short split-off fragments.
    per_doc_total = Counter(chunk.metadata["docID"] for chunk in chunks)
    per_doc_seen: Counter[int] = Counter()
    kept: list[Document] = []

    for chunk in chunks:
        content = chunk.page_content.strip()
        doc_id = chunk.metadata["docID"]
        # Keep a short page when it is the page's only chunk; it may contain a complete fact.
        if len(content) < config.min_chunk_chars and per_doc_total[doc_id] > 1:
            continue

        per_doc_seen[doc_id] += 1
        chunk.page_content = content
        chunk.metadata["chunkID"] = f"{doc_id}_{per_doc_seen[doc_id]}"
        kept.append(chunk)

    return kept


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #


def load_document_chunks(
    data_dir: str | Path | None = None,
    config: ChunkingConfig | None = None,
) -> list[Document]:
    """Load each supported local file and return clean passages with citation metadata."""
    config = config or ChunkingConfig()
    root = Path(data_dir) if data_dir is not None else settings.data_dir
    if not root.is_dir():
        raise FileNotFoundError(f"data directory not found: {root}")

    # A consistent order makes document and chunk labels stable between restarts.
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

        # Parse and clean each file independently so a damaged file does not stop ingestion.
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

        # Copy the filename and page onto the text before splitting; every child chunk inherits it.
        info = get_file_metadata(path)
        for doc in documents:
            doc_id += 1
            doc.metadata.update(info)
            doc.metadata["docID"] = doc_id
            if isinstance(doc.metadata.get("page"), int):
                doc.metadata["page_number"] = doc.metadata["page"] + 1

        chunks.extend(split_chunks(documents, config))

    # Label the final passages so retrieval and citation display refer to the same chunk.
    enriched = enrich_chunks(chunks, config)
    logger.info(
        "Ingested %d chunks from %d documents in %s", len(enriched), doc_id, root
    )
    if not enriched:
        logger.warning("No chunks produced from %s", root)
    return enriched
