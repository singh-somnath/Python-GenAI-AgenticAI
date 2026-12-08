"""Small application layer around the existing RAG functions."""

NOT_FOUND = "I could not find that information in the available documents."
SESSION_ID = "single-user"


class RagService:
    """Build indexes once and keep the visible conversation in memory."""

    def __init__(self):
        # These imports load the local reranking models once, at startup.
        from src.citationEngine import check_answer_claims
        from src.hybrid_retriever import retrieve_context
        from src.llmResponse import (
            generate_answer,
            get_retrieval_query,
            record_exchange,
            replace_last_answer,
            reset_session,
        )
        from src.loader import load_document_chunks
        from src.retriever_bm25 import build_bm25_index
        from src.retriever_faiss import get_faiss_retriever

        self.check_answer_claims = check_answer_claims
        self.retrieve_context = retrieve_context
        self.generate_answer = generate_answer
        self.get_retrieval_query = get_retrieval_query
        self.record_exchange = record_exchange
        self.replace_last_answer = replace_last_answer
        self.reset_session = reset_session
        self.documents = load_document_chunks()
        if not self.documents:
            raise ValueError("No readable documents were found in the data folder.")
        self.bm25 = build_bm25_index(self.documents)
        self.vector = get_faiss_retriever(self.documents)
        self.history = []

    def ask(self, question: str) -> dict:
        search_query = self.get_retrieval_query(question, SESSION_ID)
        context_docs = self.retrieve_context(
            search_query, self.bm25, self.vector, self.documents
        )
        context = [doc.page_content for doc in context_docs if doc.page_content.strip()]

        if not context:
            answer = NOT_FOUND
            sources = []
            self.record_exchange(SESSION_ID, question, answer)
        else:
            draft = self.generate_answer(question, context, SESSION_ID)
            supported, unsupported = self.check_answer_claims(draft, context_docs)
            # A partial answer can change the meaning, so show it only when
            # every sentence passes the citation check.
            claims_to_show = supported if supported and not unsupported else []
            answer = " ".join(claim["claim"].strip() for claim in claims_to_show) or NOT_FOUND
            self.replace_last_answer(SESSION_ID, answer)
            sources = []
            seen = set()
            for claim in claims_to_show:
                metadata = claim["document"].metadata
                source = {
                    "file_name": metadata.get("file_name", "Unknown document"),
                    "page_number": metadata.get("page_number"),
                    "chunk_id": metadata.get("chunkID"),
                }
                key = (source["file_name"], source["page_number"], source["chunk_id"])
                if key not in seen:
                    seen.add(key)
                    sources.append(source)

        turn = {"question": question, "answer": answer, "sources": sources}
        self.history.append(turn)
        return turn

    def reset(self) -> None:
        self.reset_session(SESSION_ID)
        self.history.clear()
