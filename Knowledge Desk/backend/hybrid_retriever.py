"""Retrieve hybrid search results and rerank the strongest chunks."""

from collections import defaultdict

import numpy as np
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from rank_bm25 import BM25Okapi
from sentence_transformers import cross_encoder

from backend.retriever_bm25 import tokenize_query
from backend.settings import get_settings

settings = get_settings()

# Load the cross encoder once and reuse it for each query.
model = cross_encoder.CrossEncoder(
    model_name_or_path=settings.reranker_model,
    device=settings.model_device,
)


def rerank_with_cross_encoder(
    query: str,
    documents: list[tuple[Document, float]],
) -> list[Document]:
    """Rerank fused candidates and return the five best full chunks."""
    if not documents:
        return []

    pairs = [(query, document.page_content) for document, _ in documents]
    scores = model.predict(pairs, batch_size=settings.inference_batch_size)
    ranked = sorted(
        zip(documents, scores),
        key=lambda item: item[1],
        reverse=True,
    )

    results = []
    for (document, _), score in ranked[:settings.final_context_chunks]:
        # Copy metadata so adding the score does not change the shared source chunk.
        results.append(
            Document(
                page_content=document.page_content,
                metadata={**document.metadata, "rerank_score": float(score)},
            )
        )
    return results


def fuse_and_rerank(
    query: str,
    result_lists: list[list[Document]],
) -> list[Document]:
    """Fuse ranked results with RRF, then rerank the top candidates."""
    scores = defaultdict(float)
    documents_by_id = {}

    for results in result_lists:
        for rank, document in enumerate(results, start=1):
            chunk_id = document.metadata["chunkID"]
            scores[chunk_id] += 1 / (settings.rrf_k + rank)
            documents_by_id[chunk_id] = document

    fused = sorted(scores, key=scores.get, reverse=True)[:settings.candidates_to_rerank]
    candidates = [(documents_by_id[chunk_id], scores[chunk_id]) for chunk_id in fused]
    return rerank_with_cross_encoder(query, candidates)


def retrieve_context(
    query: str,
    bm25_retriever: BM25Okapi,
    vector_retriever: VectorStoreRetriever,
    documents: list[Document],
) -> list[Document]:
    """Retrieve BM25 and FAISS candidates, fuse them, and rerank the result."""
    vector_results = vector_retriever.invoke(query)

    bm25_scores = bm25_retriever.get_scores(tokenize_query(query))
    best_indices = [
        index
        for index in np.argsort(bm25_scores)[::-1]
        if bm25_scores[index] != 0
    ][:settings.bm25_candidate_count]
    keyword_results = [documents[index] for index in best_indices]

    return fuse_and_rerank(query, [vector_results, keyword_results])
