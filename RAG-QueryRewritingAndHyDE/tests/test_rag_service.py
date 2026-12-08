import unittest
from types import SimpleNamespace

from src.rag_service import NOT_FOUND, RagService


class RagServiceTests(unittest.TestCase):
    def make_service(self, supported):
        service = RagService.__new__(RagService)
        service.documents = ["document"]
        service.bm25 = "bm25"
        service.vector = "vector"
        service.history = []
        service.get_retrieval_query = lambda question, session: "leave policy " + question
        doc = SimpleNamespace(
            page_content="Employees may carry forward five days.",
            metadata={"file_name": "Leave.pdf", "page_number": 2, "chunkID": "1_1"},
        )
        service.retrieve_context = lambda query, bm25, vector, documents: [doc]
        service.generate_answer = lambda question, context, session: (
            "Employees may carry forward five days."
        )
        service.check_answer_claims = lambda draft, docs: (supported(doc), [])
        service.replace_last_answer = lambda session, answer: None
        service.recorded = []
        service.record_exchange = lambda session, question, answer: service.recorded.append(
            (question, answer)
        )
        service.reset_session = lambda session: None
        return service

    def test_supported_answer_and_sources_are_shown(self):
        service = self.make_service(
            lambda doc: [{"claim": "Employees may carry forward five days.", "document": doc}]
        )
        searched = []
        answered = []
        original_retrieve = service.retrieve_context
        original_generate = service.generate_answer

        def record_search(query, bm25, vector, documents):
            searched.append(query)
            return original_retrieve(query, bm25, vector, documents)

        service.retrieve_context = record_search

        def record_answer(question, context, session):
            answered.append(question)
            return original_generate(question, context, session)

        service.generate_answer = record_answer
        turn = service.ask("What about carry-forward?")
        self.assertEqual(searched, ["leave policy What about carry-forward?"])
        self.assertEqual(answered, ["What about carry-forward?"])
        self.assertEqual(turn["answer"], "Employees may carry forward five days. [1]")
        self.assertEqual(turn["sources"][0]["citation_number"], 1)
        self.assertEqual(turn["sources"][0]["file_name"], "Leave.pdf")
        self.assertEqual(turn["sources"][0]["page_number"], 2)
        self.assertEqual(turn["sources"][0]["chunk_id"], "1_1")
        self.assertEqual(service.history, [turn])

    def test_multiple_claims_reuse_numbers_for_the_same_chunk(self):
        service = self.make_service(lambda doc: [])
        second_doc = SimpleNamespace(
            page_content="Benefits are described here.",
            metadata={"file_name": "Benefits.pdf", "page_number": 4, "chunkID": "2_1"},
        )
        original_retrieve = service.retrieve_context
        service.retrieve_context = lambda *args: original_retrieve(*args) + [second_doc]
        service.check_answer_claims = lambda draft, docs: ([
            {"claim": "First fact.", "document": docs[0]},
            {"claim": "Second fact.", "document": second_doc},
            {"claim": "Third fact.", "document": docs[0]},
        ], [])

        turn = service.ask("Summarize the policies")

        self.assertEqual(turn["answer"], "First fact. [1] Second fact. [2] Third fact. [1]")
        self.assertEqual(
            [(source["citation_number"], source["file_name"], source["page_number"])
             for source in turn["sources"]],
            [(1, "Leave.pdf", 2), (2, "Benefits.pdf", 4)],
        )

    def test_unsupported_answer_abstains(self):
        service = self.make_service(lambda doc: [])
        turn = service.ask("What is the cash bonus?")
        self.assertEqual(turn["answer"], NOT_FOUND)
        self.assertEqual(turn["sources"], [])

    def test_partly_unsupported_answer_abstains_without_sources(self):
        service = self.make_service(
            lambda doc: [{"claim": "Employees may carry forward five days.", "document": doc}]
        )
        service.check_answer_claims = lambda draft, docs: (
            [{"claim": "Employees may carry forward five days.", "document": docs[0]}],
            [{"claim": "They receive a cash bonus."}],
        )
        service.generate_answer = lambda question, context, session: (
            "Employees may carry forward five days. They receive a cash bonus."
        )
        saved = []
        service.replace_last_answer = lambda session, answer: saved.append(answer)
        turn = service.ask("What is the leave policy?")
        self.assertEqual(turn["answer"], NOT_FOUND)
        self.assertEqual(turn["sources"], [])
        self.assertEqual(saved, [NOT_FOUND])

    def test_provider_error_is_not_reported_as_not_found(self):
        service = self.make_service(lambda doc: [])

        def fail_answer(question, context, session):
            raise ConnectionError("provider unavailable")

        service.generate_answer = fail_answer
        with self.assertRaises(ConnectionError):
            service.ask("What is the leave policy?")
        self.assertEqual(service.history, [])

    def test_empty_context_skips_the_llm(self):
        service = self.make_service(lambda doc: [])
        service.retrieve_context = lambda query, bm25, vector, documents: []
        service.generate_answer = lambda *args: self.fail("LLM should not be called")
        self.assertEqual(service.ask("Unknown question")["answer"], NOT_FOUND)
        self.assertEqual(service.recorded, [("Unknown question", NOT_FOUND)])


if __name__ == "__main__":
    unittest.main()
