"""Coordinate retrieval, answer checking, citations, and conversation state."""

NOT_FOUND = "I could not find that information in the available documents."
GREETING_FALLBACK = "Hello! Ask me a question about your documents, and I’ll look for an answer."


class RagService:
    """Run the shared RAG flow for the API and terminal application."""

    def __init__(self):
        self.history = []
        self._load_pipeline()

    def _load_pipeline(self):
        """Load the project modules and build both retrievers once at startup."""
        # Keep these imports here so importing RagService does not load the ML models.
        from backend.citationEngine import check_answer_claims
        from backend.hybrid_retriever import retrieve_context
        from backend.llmResponse import (
            analyze_turn,
            generate_answer,
        )
        from backend.loader import load_document_chunks
        from backend.retriever_bm25 import build_bm25_index
        from backend.retriever_faiss import get_faiss_retriever

        self.check_answer_claims = check_answer_claims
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
        history: list[dict] | None = None,
    ) -> dict:
        """Answer a question using supplied browser history or terminal history."""
        recent_history = self.history if history is None else history
        turn_analysis = self.analyze_turn(question, recent_history)
        if turn_analysis["intent"] in {"greeting", "capability_question"}:
            answer = turn_analysis["reply"] or GREETING_FALLBACK
            turn = {"question": question, "answer": answer, "sources": []}
            if history is None:
                self.history.append(turn)
            return turn

        context_docs = self._find_context(turn_analysis["search_query"])
        context = [doc.page_content for doc in context_docs if doc.page_content.strip()]

        if not context:
            answer = NOT_FOUND
            sources = []
        else:
            draft = self.generate_answer(question, context, recent_history)
            supported, unsupported = self.check_answer_claims(draft, context_docs)
            answer, sources = self._add_citations(supported, unsupported)

        turn = {"question": question, "answer": answer, "sources": sources}
        if history is None:
            self.history.append(turn)
        return turn

    def _find_context(self, search_query: str):
        """Retrieve document chunks for the standalone query prepared for this turn."""
        return self.retrieve_context(
            search_query, self.bm25, self.vector, self.documents
        )

    
    def _prepare_context(retrieved_chunks):

        llm_context = []
        source_map = {}

        for index, chunk in enumerate(
            retrieved_chunks, start=1
        ):
            source_id = f"S{index}"

            llm_context.append({
                "source_id": source_id,
                "content": chunk.page_content
            })

            source_map[source_id] = {
                "chunk_id": chunk.metadata.get("chunk_id"),
                "document_id": chunk.metadata.get("document_id"),
                "file_name": chunk.metadata.get("file_name"),
                "file_url": chunk.metadata.get("file_url"),
                "page_number": chunk.metadata.get("page_number"),
                "section": chunk.metadata.get("section"),
                "content": chunk.page_content
            }

        return llm_context, source_map

    def _add_citations(self, supported, unsupported):
        """Return a fully supported answer with numbered, deduplicated sources."""
        # Dropping unsupported sentences could change the meaning of a partial answer.
        if unsupported or not supported:
            return NOT_FOUND, []

        sources = []
        source_numbers = {}
        cited_sentences = []

        for claim in supported:
            metadata = claim["document"].metadata
            source_key = (
                metadata.get("file_name"),
                metadata.get("page_number"),
                metadata.get("chunkID"),
            )

            if source_key not in source_numbers:
                citation_number = len(sources) + 1
                source_numbers[source_key] = citation_number
                sources.append({
                    "citation_number": citation_number,
                    "file_name": metadata.get("file_name", "Unknown document"),
                    "page_number": metadata.get("page_number"),
                    "chunk_id": metadata.get("chunkID"),
                })

            citation_number = source_numbers[source_key]
            cited_sentences.append(f'{claim["claim"].strip()} [{citation_number}]')

        answer = " ".join(cited_sentences)
        return answer or NOT_FOUND, sources if answer else []

    def reset(self) -> None:
        """Clear the terminal conversation history."""
        self.history.clear()
