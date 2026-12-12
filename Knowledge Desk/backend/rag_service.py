"""Coordinate retrieval, answer generation, citations, and conversation state."""

import re
from typing import Any

from langchain_core.documents import Document

from backend.llmResponse import AnswerWithCitations

NOT_FOUND = "I could not find that information in the available documents."
GREETING_FALLBACK = "Hello! Ask me a question about your documents, and I’ll look for an answer."


class RagService:
    """Run the shared RAG flow for the API and terminal application."""

    def __init__(self) -> None:
        self.history: list[dict[str, Any]] = []
        self._load_pipeline()

    def _load_pipeline(self) -> None:
        """Load documents and build both retrievers once at startup."""
        # Keep these imports here so importing RagService does not load ML models.
        from backend.hybrid_retriever import retrieve_context
        from backend.llmResponse import analyze_turn, generate_answer
        from backend.loader import load_document_chunks
        from backend.retriever_bm25 import build_bm25_index
        from backend.retriever_faiss import get_faiss_retriever

        self.retrieve_context = retrieve_context
        self.analyze_turn = analyze_turn
        self.generate_answer = generate_answer

        self.documents = load_document_chunks()
        if not self.documents:
            raise ValueError("No readable documents were found in the data folder.")

        self.bm25 = build_bm25_index(self.documents)
        self.vector = get_faiss_retriever(self.documents)

    def ask(
        self,
        question: str,
        history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Answer using browser-supplied history or this process's terminal history."""
        recent_history = self.history if history is None else history
        turn_analysis = self.analyze_turn(question, recent_history)

        if turn_analysis["intent"] in {"greeting", "capability_question"}:
            answer = turn_analysis["reply"] or GREETING_FALLBACK
            turn = {"question": question, "answer": answer, "sources": []}
            if history is None:
                self.history.append(turn)
            return turn

        context_docs = self._find_context(turn_analysis["search_query"])
        context, source_map = self._prepare_context(context_docs)

        if not context:
            answer = NOT_FOUND
            sources = []
        else:
            generated_result = self.generate_answer(question, context, recent_history)
            answer, sources = self._resolve_citations(generated_result, source_map)

        turn = {"question": question, "answer": answer, "sources": sources}
        if history is None:
            self.history.append(turn)
        return turn

    def _find_context(self, search_query: str) -> list[Document]:
        """Retrieve and rerank chunks for the standalone query."""
        return self.retrieve_context(
            search_query, self.bm25, self.vector, self.documents
        )

    @staticmethod
    def _prepare_context(
        retrieved_chunks: list[Document],
    ) -> tuple[list[dict[str, str]], dict[str, dict[str, Any]]]:
        """Build model context and a compact map for returned citations."""
        llm_context = []
        source_map = {}

        for index, chunk in enumerate(retrieved_chunks, start=1):
            source_id = f"S{index}"
            llm_context.append({
                "source_id": source_id,
                "content": chunk.page_content,
            })
            source_map[source_id] = {
                "chunk_id": chunk.metadata.get("chunkID"),
                "file_name": chunk.metadata.get("file_name"),
                "page_number": chunk.metadata.get("page_number"),
            }

        return llm_context, source_map

    @staticmethod
    def _resolve_citations(
        result: AnswerWithCitations,
        source_map: dict[str, dict[str, Any]],
    ) -> tuple[str, list[dict[str, Any]]]:
        """Map known model source IDs to compact, numbered UI source records."""
        answer = result.answer
        inline_ids = list(dict.fromkeys(re.findall(r"\[(S\d+)\]", answer)))
        valid_ids = [source_id for source_id in inline_ids if source_id in source_map]
        citation_numbers = {
            source_id: number for number, source_id in enumerate(valid_ids, start=1)
        }

        def replace_source(match: re.Match[str]) -> str:
            source_id = match.group(1)
            number = citation_numbers.get(source_id)
            return f"[{number}]" if number is not None else ""

        answer = re.sub(r"\[(S\d+)\]", replace_source, answer)
        sources = [
            {
                "citation_number": citation_numbers[source_id],
                "file_name": source_map[source_id]["file_name"],
                "page_number": source_map[source_id]["page_number"],
                "chunk_id": source_map[source_id]["chunk_id"],
            }
            for source_id in valid_ids
        ]
        return answer, sources

    def reset(self) -> None:
        """Clear terminal conversation history."""
        self.history.clear()
