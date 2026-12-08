import unittest
from unittest.mock import patch

from langchain_core.documents import Document

from src import hybrid_retriever


class RerankingTests(unittest.TestCase):
    def test_selected_documents_keep_their_reranker_scores(self):
        first = Document(page_content="First passage", metadata={"chunkID": "1"})
        second = Document(page_content="Second passage", metadata={"chunkID": "2"})
        candidates = [(first, 0.02), (second, 0.01)]

        with patch.object(hybrid_retriever.model, "predict", return_value=[0.2, 0.8]):
            with patch.object(
                hybrid_retriever, "select_relevant_sentences", side_effect=lambda query, docs: docs
            ):
                selected = hybrid_retriever.rerank_with_cross_encoder("question", candidates)

        self.assertEqual([doc.metadata["chunkID"] for doc in selected], ["2", "1"])
        self.assertEqual([doc.metadata["rerank_score"] for doc in selected], [0.8, 0.2])


if __name__ == "__main__":
    unittest.main()
