"""Test RAG orchestration, abstention, citations, and conversation recording."""

import unittest
from types import SimpleNamespace

from backend.rag_service import NOT_FOUND, RagService


class RagServiceTests(unittest.TestCase):
    """Exercise the RAG service using lightweight stubbed pipeline stages."""

    def make_service(self, supported):
        """Build a service with stubbed retrieval and answer stages for a test."""
        service = RagService.__new__(RagService)
        service.documents = ["document"]
        service.bm25 = "bm25"
        service.vector = "vector"
        service.history = []
        service.analyze_turn = lambda question, history: {
            "intent": "document_question",
            "search_query": "leave policy " + question,
            "reply": "",
        }
        doc = SimpleNamespace(
            page_content="Employees may carry forward five days.",
            metadata={"file_name": "Leave.pdf", "page_number": 2, "chunkID": "1_1"},
        )
        service.retrieve_context = lambda query, bm25, vector, documents: [doc]
        service.generate_answer = lambda question, context, history: (
            "Employees may carry forward five days."
        )
        service.check_answer_claims = lambda draft, docs: (supported(doc), [])
        return service

    def test_supported_answer_and_sources_are_shown(self):
        """Check supported claims are returned with matching numbered sources."""
        service = self.make_service(
            lambda doc: [{"claim": "Employees may carry forward five days.", "document": doc}]
        )
        searched = []
        answered = []
        original_retrieve = service.retrieve_context
        original_generate = service.generate_answer

        def record_search(query, bm25, vector, documents):
            """Capture rewritten search text before calling the retrieval stub."""
            searched.append(query)
            return original_retrieve(query, bm25, vector, documents)

        service.retrieve_context = record_search

        def record_answer(question, context, history):
            """Capture the original question before calling the answer stub."""
            answered.append(question)
            return original_generate(question, context, history)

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
        """Check repeated citations reuse a number while new chunks get new numbers."""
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
        """Check an unsupported draft is replaced with not-found and no sources."""
        service = self.make_service(lambda doc: [])
        turn = service.ask("What is the cash bonus?")
        self.assertEqual(turn["answer"], NOT_FOUND)
        self.assertEqual(turn["sources"], [])

    def test_partly_unsupported_answer_abstains_without_sources(self):
        """Check one unsupported sentence causes the whole answer to abstain."""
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
        turn = service.ask("What is the leave policy?")
        self.assertEqual(turn["answer"], NOT_FOUND)
        self.assertEqual(turn["sources"], [])
        self.assertEqual(service.history[0]["answer"], NOT_FOUND)

    def test_claim_check_failure_does_not_save_the_unshown_draft(self):
        """Check a draft is not saved if its citation verification raises."""
        service = self.make_service(lambda doc: [])

        def fail_check(draft, documents):
            """Simulate an error during the answer support check."""
            raise RuntimeError("claim checker failed")

        service.check_answer_claims = fail_check

        with self.assertRaisesRegex(RuntimeError, "claim checker failed"):
            service.ask("What is the leave policy?")

        self.assertEqual(service.history, [])

    def test_provider_error_is_not_reported_as_not_found(self):
        """Check provider failures propagate as errors instead of not-found answers."""
        service = self.make_service(lambda doc: [])

        def fail_answer(question, context, session):
            """Simulate an upstream provider connection failure."""
            raise ConnectionError("provider unavailable")

        service.generate_answer = fail_answer
        with self.assertRaises(ConnectionError):
            service.ask("What is the leave policy?")
        self.assertEqual(service.history, [])

    def test_empty_context_skips_the_llm(self):
        """Check retrieval with no context skips generation and records not-found."""
        service = self.make_service(lambda doc: [])
        service.retrieve_context = lambda query, bm25, vector, documents: []
        service.generate_answer = lambda *args: self.fail("LLM should not be called")
        self.assertEqual(service.ask("Unknown question")["answer"], NOT_FOUND)
        self.assertEqual(service.history[0]["answer"], NOT_FOUND)

    def test_browser_history_is_used_without_mutating_terminal_history(self):
        """Check browser context is passed into rewrite and answer without session storage."""
        service = self.make_service(lambda doc: [])
        browser_history = [{"question": "Earlier question", "answer": "Earlier answer."}]
        received = []
        service.analyze_turn = lambda question, history: (
            received.append(("rewrite", history))
            or {"intent": "greeting", "search_query": "", "reply": "Hello!"}
        )

        service.ask("Hi", history=browser_history)

        self.assertEqual(received, [("rewrite", browser_history)])
        self.assertEqual(service.history, [])

    def test_standalone_greeting_is_saved_without_retrieval(self):
        """Check greetings are recorded and answered without searching documents."""
        service = self.make_service(lambda doc: [])
        service.analyze_turn = lambda question, history: {
            "intent": "greeting", "search_query": "", "reply": "Hello! Ask me about your documents."
        }
        service.retrieve_context = lambda *args: self.fail("Greeting should skip retrieval")

        turn = service.ask("Hi")

        self.assertEqual(turn["answer"], "Hello! Ask me about your documents.")
        self.assertEqual(turn["sources"], [])
        self.assertEqual(service.history, [turn])

    def test_capability_question_skips_document_retrieval_and_answer_generation(self):
        """Answer general app capability questions without entering document RAG."""
        service = self.make_service(lambda doc: [])
        capability_reply = (
            "I can answer questions from the indexed documents, summarize them, "
            "show citations, and help with follow-ups."
        )
        service.analyze_turn = lambda question, history: {
            "intent": "capability_question",
            "search_query": "",
            "reply": capability_reply,
        }
        service.retrieve_context = lambda *args: self.fail(
            "Capability questions should not retrieve documents"
        )
        service.generate_answer = lambda *args: self.fail(
            "Capability questions should not generate a RAG answer"
        )

        turn = service.ask("How can you help me?")

        self.assertEqual(turn["answer"], capability_reply)
        self.assertEqual(turn["sources"], [])
        self.assertEqual(service.history, [turn])

    def test_greeting_with_a_question_stays_on_document_path(self):
        """Check a greeting containing a question still uses document retrieval."""
        service = self.make_service(lambda doc: [])
        service.analyze_turn = lambda question, history: {
            "intent": "document_question",
            "search_query": "What is the leave policy?",
            "reply": "",
        }
        searched = []
        service.retrieve_context = lambda query, *args: searched.append(query) or []

        turn = service.ask("Hi, what is the leave policy?")

        self.assertEqual(searched, ["What is the leave policy?"])
        self.assertEqual(turn["answer"], NOT_FOUND)


if __name__ == "__main__":
    unittest.main()
