"""Test RAG orchestration, source-ID citations, and conversation recording."""

import unittest
from types import SimpleNamespace

from backend.llmResponse import AnswerWithCitations
from backend.rag_service import NOT_FOUND, RagService


class RagServiceTests(unittest.TestCase):
    """Exercise the RAG service using lightweight stubbed pipeline stages."""

    def make_service(self, answer=None):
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
        service.doc = SimpleNamespace(
            page_content="Employees may carry forward five days.",
            metadata={
                "file_name": "Leave.pdf",
                "page_number": 2,
                "chunkID": "1_1",
            },
        )
        service.retrieve_context = lambda query, bm25, vector, documents: [service.doc]
        service.generate_answer = lambda question, context, history: answer or AnswerWithCitations(
            answer="Employees may carry forward five days. [S1]",
        )
        return service

    def test_answer_source_ids_become_numbered_sources(self):
        """Check model source IDs become UI citation numbers and source metadata."""
        service = self.make_service()
        searched = []
        answered = []
        original_retrieve = service.retrieve_context
        original_generate = service.generate_answer

        def record_search(query, bm25, vector, documents):
            searched.append(query)
            return original_retrieve(query, bm25, vector, documents)

        def record_answer(question, context, history):
            answered.append((question, context))
            return original_generate(question, context, history)

        service.retrieve_context = record_search
        service.generate_answer = record_answer

        turn = service.ask("What about carry-forward?")

        self.assertEqual(searched, ["leave policy What about carry-forward?"])
        self.assertEqual(answered[0][0], "What about carry-forward?")
        self.assertEqual(answered[0][1][0]["source_id"], "S1")
        self.assertEqual(turn["answer"], "Employees may carry forward five days. [1]")
        self.assertEqual(turn["sources"][0]["citation_number"], 1)
        self.assertEqual(turn["sources"][0]["file_name"], "Leave.pdf")
        self.assertEqual(turn["sources"][0]["page_number"], 2)
        self.assertEqual(turn["sources"][0]["chunk_id"], "1_1")
        self.assertEqual(service.history, [turn])

    def test_repeated_source_ids_reuse_number_and_distinct_sources_get_new_numbers(self):
        """Check a repeated source keeps its number and another source gets the next."""
        service = self.make_service(AnswerWithCitations(
            answer="First fact [S1]. Second fact [S2]. Another fact [S1].",
        ))
        second_doc = SimpleNamespace(
            page_content="Benefits are described here.",
            metadata={
                "file_name": "Benefits.pdf",
                "page_number": 4,
                "chunkID": "2_1",
            },
        )
        original_retrieve = service.retrieve_context
        service.retrieve_context = lambda *args: original_retrieve(*args) + [second_doc]

        turn = service.ask("Summarize the policies")

        self.assertEqual(
            turn["answer"],
            "First fact [1]. Second fact [2]. Another fact [1].",
        )
        self.assertEqual(
            [(source["citation_number"], source["file_name"], source["page_number"], source["chunk_id"])
             for source in turn["sources"]],
            [(1, "Leave.pdf", 2, "1_1"), (2, "Benefits.pdf", 4, "2_1")],
        )

    def test_empty_context_returns_not_found_without_calling_llm(self):
        """Check empty retrieval skips answer generation and returns no sources."""
        service = self.make_service()
        service.retrieve_context = lambda query, bm25, vector, documents: []
        service.generate_answer = lambda *args: self.fail("LLM should not be called")

        turn = service.ask("Unknown question")

        self.assertEqual(turn["answer"], NOT_FOUND)
        self.assertEqual(turn["sources"], [])
        self.assertEqual(service.history, [turn])

    def test_provider_error_propagates_without_saving_failed_turn(self):
        """Check provider failures remain errors and are not saved as answers."""
        service = self.make_service()

        def fail_answer(question, context, history):
            raise ConnectionError("provider unavailable")

        service.generate_answer = fail_answer
        with self.assertRaises(ConnectionError):
            service.ask("What is the leave policy?")

        self.assertEqual(service.history, [])

    def test_browser_history_is_used_without_mutating_terminal_history(self):
        """Check browser history is passed to classification without server storage."""
        service = self.make_service()
        browser_history = [{"question": "Earlier question", "answer": "Earlier answer."}]
        received = []
        service.analyze_turn = lambda question, history: (
            received.append((question, history))
            or {"intent": "greeting", "search_query": "", "reply": "Hello!"}
        )

        service.ask("Hi", history=browser_history)

        self.assertEqual(received, [("Hi", browser_history)])
        self.assertEqual(service.history, [])

    def test_standalone_greeting_is_saved_without_retrieval(self):
        """Check greetings are answered and saved without entering document retrieval."""
        service = self.make_service()
        service.analyze_turn = lambda question, history: {
            "intent": "greeting", "search_query": "", "reply": "Hello! Ask me about your documents."
        }
        service.retrieve_context = lambda *args: self.fail("Greeting should skip retrieval")

        turn = service.ask("Hi")

        self.assertEqual(turn["answer"], "Hello! Ask me about your documents.")
        self.assertEqual(turn["sources"], [])
        self.assertEqual(service.history, [turn])

    def test_capability_question_skips_document_retrieval_and_answer_generation(self):
        """Answer app capability questions without entering document RAG."""
        service = self.make_service()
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

    def test_question_with_greeting_stays_on_document_path(self):
        """Check a greeting combined with a document question still retrieves context."""
        service = self.make_service()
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
