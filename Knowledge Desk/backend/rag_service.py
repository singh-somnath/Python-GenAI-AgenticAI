"""Connect document search, model answers, citations, and chat history."""

import re
from typing import Any

from langchain_core.documents import Document

from backend.llmResponse import AnswerWithCitations

NOT_FOUND = "I could not find that information in the available documents."
GREETING_FALLBACK = "Hello! Ask me a question about your documents, and I’ll look for an answer."


class RagService:
    """Run the same document-answering steps for the browser and terminal."""

    def __init__(self) -> None:
        self.history: list[dict[str, Any]] = []
        self._load_pipeline()

    def _load_pipeline(self) -> None:
        """Load documents and prepare search tools once, rather than per question."""
        # Delay these imports so simply importing the API does not load local ML models.
        from backend.hybrid_retriever import retrieve_context
        from backend.llmResponse import analyze_turn, generate_answer
        from backend.loader import load_document_chunks
        from backend.retriever_bm25 import build_bm25_index
        from backend.retriever_faiss import get_faiss_retriever

        self.retrieve_context = retrieve_context
        self.analyze_turn = analyze_turn
        self.generate_answer = generate_answer

        # Both search methods must use the same chunks so their results can be combined.
        self.documents = load_document_chunks()
        if not self.documents:
            raise ValueError("No readable documents were found in the data folder.")

        # BM25 searches words; FAISS searches meaning. They are built once and reused.
        self.bm25 = build_bm25_index(self.documents)
        self.vector = get_faiss_retriever(self.documents)

    def ask(
        self,
        question: str,
        history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Handle one question and save it only when this is terminal chat."""
        # The browser owns its saved chats and sends the selected chat's recent turns.
        # Terminal use has no browser, so it keeps turns in this service instance instead.
        recent_history = self.history if history is None else history
        # Classify the message and expand references such as "what about carry-forward?" for search.
        turn_analysis = self.analyze_turn(question, recent_history)

        if turn_analysis["intent"] in {"greeting", "capability_question"}:
            # Greetings and feature questions do not need document search.
            answer = turn_analysis["reply"] or GREETING_FALLBACK
            turn = {"question": question, "answer": answer, "sources": []}
            if history is None:
                self.history.append(turn)
            return turn

        # Search with the rewritten query, but answer using the user's original wording.
        context_docs = self._find_context(turn_analysis["search_query"])
        context, source_map = self._prepare_context(context_docs)

        if not context:
            # No passages means there is no evidence to give the model.
            answer = NOT_FOUND
            sources = []
        else:
            # The model writes from retrieved passages; citations are mapped back to their files below.
            generated_result = self.generate_answer(question, context, recent_history)
            answer, sources = self._resolve_citations(generated_result, source_map)

        turn = {"question": question, "answer": answer, "sources": sources}
        if history is None:
            self.history.append(turn)
        return turn

    def _find_context(self, search_query: str) -> list[Document]:
        """Run the combined keyword and meaning search, including its reranking step."""
        return self.retrieve_context(
            search_query, self.bm25, self.vector, self.documents
        )

    @staticmethod
    def _prepare_context(
        retrieved_chunks: list[Document],
    ) -> tuple[list[dict[str, str]], dict[str, dict[str, Any]]]:
        """Give passages short IDs for the model and keep their display details for later."""
        llm_context = []
        source_map = {}

        for index, chunk in enumerate(retrieved_chunks, start=1):
            # IDs make it easier for the model to refer to passages without inventing filenames.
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
        """Turn model source IDs into numbered citations the UI can link to filenames/pages."""
        answer = result.answer
        # Keep each ID once for the source list, even if the answer cites it several times.
        inline_ids = list(dict.fromkeys(re.findall(r"\[(S\d+)\]", answer)))
        # Only retrieved passages can become sources; discard IDs the model made up.
        valid_ids = [source_id for source_id in inline_ids if source_id in source_map]
        citation_numbers = {
            source_id: number for number, source_id in enumerate(valid_ids, start=1)
        }

        def replace_source(match: re.Match[str]) -> str:
            source_id = match.group(1)
            number = citation_numbers.get(source_id)
            return f"[{number}]" if number is not None else ""

        # Replace internal IDs with short numbers that match the source chips in the interface.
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
        """Clear turns held by the terminal service instance."""
        self.history.clear()
