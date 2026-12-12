"""Coordinate retrieval, answer checking, citations, and conversation state."""

NOT_FOUND = "I could not find that information in the available documents."
GREETING_FALLBACK = "Hello! Ask me a question about your documents, and I’ll look for an answer."
import re
from backend.llmResponse import AnswerWithCitations
from langchain_core.documents import Document

class RagService:
    """Run the shared RAG flow for the API and terminal application."""

    def __init__(self):
        self.history = []
        self._load_pipeline()

    def _load_pipeline(self):
        """Load the project modules and build both retrievers once at startup."""
        # Keep these imports here so importing RagService does not load the ML models.        
        from backend.hybrid_retriever import retrieve_context
        from backend.llmResponse import (
            analyze_turn,
            generate_answer,
        )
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

    def ask(self, question: str,history: list[dict] | None = None,) -> dict:
        """Answer a question using supplied browser history or terminal history."""
        try:
        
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
        except Exception as e:
            raise e

    def _find_context(self, search_query: str):
        """Retrieve document chunks for the standalone query prepared for this turn."""
        return self.retrieve_context(
            search_query, self.bm25, self.vector, self.documents
        )

    
    def _prepare_context(self,retrieved_chunks :list[Document]):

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
                "docID": chunk.metadata.get("docID"),
                "file_name": chunk.metadata.get("file_name"),
                "file_path": chunk.metadata.get("file_path"),
                "page_number": chunk.metadata.get("page_number"),
                "char_count": chunk.metadata.get("char_count"),
                "content": chunk.page_content
            }

        return llm_context, source_map
   

    def _resolve_citations(self,result: AnswerWithCitations,source_map: dict) -> tuple[str, list]:

        answer = result.answer
        # Extract inline source IDs from answer
        inline_ids = list(dict.fromkeys(re.findall(r"\[(S\d+)\]", answer)))

        # Only accept known source IDs
        valid_ids = [source_id for source_id in inline_ids if source_id in source_map]

        # Map source IDs to display citation numbers
        citation_numbers = { source_id: index for index, source_id in enumerate(valid_ids, start=1) }

        # Replace [S1] with [1]
        def replace_source(match):
            source_id = match.group(1)

            if source_id in citation_numbers:
                return f"[{citation_numbers[source_id]}]"

            return ""

        answer = re.sub(r"\[(S\d+)\]",replace_source,answer)

        # Build final citation objects
        citations = []

        for source_id in valid_ids:

            source = source_map[source_id]

            citations.append({
                "citation_id": citation_numbers[source_id],
                "source_id": source_id,
                "docID": source.get("docID"),
                "file_name": source.get("file_name"),
                "file_path": source.get("file_path"),
                "page_number": source.get("page_number"),
                "char_count": source.get("char_count"),
                "excerpt": source.get("content")
            })

        return answer, citations

    def reset(self) -> None:
        """Clear the terminal conversation history."""
        self.history.clear()
