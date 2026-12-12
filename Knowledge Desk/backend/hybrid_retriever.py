"""Combine meaning-based and keyword search, then put the best passages first."""

from collections import defaultdict

import numpy as np
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from rank_bm25 import BM25Okapi
from sentence_transformers import cross_encoder

from backend.retriever_bm25 import tokenize_query
from backend.settings import get_settings

settings = get_settings()

# This local cross-encoder compares each query with a candidate passage.
# It helps sort passages by likely usefulness; it does not write or verify answers.
model = cross_encoder.CrossEncoder(
    model_name_or_path=settings.reranker_model,
    device=settings.model_device,
)


def rerank_with_cross_encoder(
    query: str,
    documents: list[Document],
) -> list[Document]:
    """Use the cross-encoder to sort candidates, keeping their full text for answering."""
    if not documents:
        return []

    # Score every query/passage pair together for efficient model inference.
    pairs = [(query, document.page_content) for document in documents]
    scores = model.predict(pairs, batch_size=settings.inference_batch_size)
    ranked = sorted(
        zip(documents, scores),
        key=lambda item: item[1],
        reverse=True,
    )

    return [
        document
        for document, _score in ranked[:settings.final_context_chunks]
    ]


def fuse_and_rerank(
    query: str,
    result_lists: list[list[Document]],
) -> list[Document]:
    """Blend the two search lists, then apply the more focused cross-encoder ranking."""
    scores = defaultdict(float)
    documents_by_id = {}

    for results in result_lists:
        for rank, document in enumerate(results, start=1):
            chunk_id = document.metadata["chunkID"]
            # Reciprocal-rank fusion rewards a passage found high in either search list.
            scores[chunk_id] += 1 / (settings.rrf_k + rank)
            documents_by_id[chunk_id] = document

    fused = sorted(scores, key=scores.get, reverse=True)[:settings.candidates_to_rerank]
    candidates = [documents_by_id[chunk_id] for chunk_id in fused]
    return rerank_with_cross_encoder(query, candidates)


def retrieve_context(
    query: str,
    bm25_retriever: BM25Okapi,
    vector_retriever: VectorStoreRetriever,
    documents: list[Document],
) -> list[Document]:
    """Search by meaning and keywords, combine matches, and return the best passages."""
    # Semantic search can find related wording; BM25 finds exact shared words.
    vector_results = vector_retriever.invoke(query)

    # BM25 scores every passage; only nonzero keyword matches join the candidate list.
    bm25_scores = bm25_retriever.get_scores(tokenize_query(query))
    best_indices = [
        index
        for index in np.argsort(bm25_scores)[::-1]
        if bm25_scores[index] != 0
    ][:settings.bm25_candidate_count]
    keyword_results = [documents[index] for index in best_indices]

    # Combine both lists so either search method can contribute useful evidence.
    return fuse_and_rerank(query, [vector_results, keyword_results])
