"""Test hybrid retrieval candidate pruning and cross-encoder reranking."""

import unittest
from unittest.mock import patch

from langchain_core.documents import Document

from backend import hybrid_retriever


class RerankingTests(unittest.TestCase):
    """Exercise reranking order and candidate limits."""

    def test_reranking_returns_ranked_full_chunks_without_extra_metadata(self):
        """Check reranking returns the original full chunks in score order."""
        first = Document(page_content="First passage", metadata={"chunkID": "1"})
        second = Document(page_content="Second passage", metadata={"chunkID": "2"})
        candidates = [first, second]

        with patch.object(hybrid_retriever.model, "predict", return_value=[0.2, 0.8]):
            selected = hybrid_retriever.rerank_with_cross_encoder("question", candidates)

        self.assertEqual([doc.metadata["chunkID"] for doc in selected], ["2", "1"])
        self.assertEqual([doc.page_content for doc in selected], ["Second passage", "First passage"])
        self.assertIs(selected[0], second)
        self.assertIs(selected[1], first)

    def test_rrf_limits_candidates_before_the_cross_encoder(self):
        """Check reciprocal-rank fusion limits candidates passed to reranking."""
        first = Document(page_content="First", metadata={"chunkID": "1"})
        second = Document(page_content="Second", metadata={"chunkID": "2"})
        third = Document(page_content="Third", metadata={"chunkID": "3"})
        result_lists = [[first, second], [third, first]]
        captured = []

        with patch.object(hybrid_retriever.settings, "candidates_to_rerank", 2):
            with patch.object(
                hybrid_retriever,
                "rerank_with_cross_encoder",
                side_effect=lambda query, candidates: captured.extend(candidates) or [],
            ):
                hybrid_retriever.fuse_and_rerank("question", result_lists)

        self.assertEqual([document.metadata["chunkID"] for document in captured], ["1", "3"])


if __name__ == "__main__":
    unittest.main()
