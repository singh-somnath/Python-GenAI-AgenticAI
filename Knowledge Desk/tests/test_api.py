"""Test the HTTP API's health, browser-context chat, validation, and logging."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app as api


class FakeService:
    """Small stand-in for the RAG service used by API route tests."""

    def __init__(self):
        """Initialize the fake and keep track of the chat input it receives."""
        self.calls = []

    def ask(self, question, history=None):
        """Return a predictable answer and record the request's recent turns."""
        self.calls.append((question, history))
        return {"question": question, "answer": "Found it.", "sources": []}


class ApiTests(unittest.TestCase):
    """Exercise the FastAPI routes through its in-process test client."""

    def test_health_and_chat_receive_browser_conversation_context(self):
        """Check health and ensure chat passes the selected conversation history."""
        with patch.object(api, "RagService", FakeService):
            with TestClient(api.app) as client:
                self.assertEqual(client.get("/api/health").json(), {
                    "status": "ready",
                    "max_history_turns": api.settings.max_history_turns,
                })
                response = client.post("/api/chat", json={
                    "conversation_id": "00000000-0000-0000-0000-000000000001",
                    "question": " What about carry-forward? ",
                    "history": [{
                        "question": "What is the leave policy?",
                        "answer": "It describes leave.",
                    }],
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["answer"], "Found it.")
                self.assertEqual(
                    api.app.state.rag.calls,
                    [(
                        "What about carry-forward?",
                        [{"question": "What is the leave policy?", "answer": "It describes leave."}],
                    )],
                )

                too_many_turns = [{
                    "question": "Earlier question",
                    "answer": "Earlier answer",
                }] * (api.settings.max_history_turns + 1)
                over_limit = client.post("/api/chat", json={
                    "conversation_id": "00000000-0000-0000-0000-000000000001",
                    "question": "Follow up",
                    "history": too_many_turns,
                })
                self.assertEqual(over_limit.status_code, 422)

                blank = client.post("/api/chat", json={
                    "conversation_id": "00000000-0000-0000-0000-000000000001",
                    "question": "   ",
                })
                self.assertEqual(blank.status_code, 422)

    def test_chat_failure_logs_reference_without_sensitive_error_text(self):
        """Check failures are traceable while exception details stay out of logs."""
        class FailingService(FakeService):
            """Raise an error containing sensitive text to exercise safe logging."""

            def ask(self, question, history=None):
                """Simulate a provider error that must not be exposed or logged."""
                raise RuntimeError("private prompt and provider detail")

        with patch.object(api, "RagService", FailingService):
            with TestClient(api.app) as client:
                with self.assertLogs("api.app", level="ERROR") as captured:
                    response = client.post("/api/chat", json={
                        "conversation_id": "00000000-0000-0000-0000-000000000001",
                        "question": "Question",
                    })

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"], "The answer could not be generated.")
        self.assertTrue(response.headers["X-Request-ID"])
        log_output = "\n".join(captured.output)
        self.assertIn(response.headers["X-Request-ID"], log_output)
        self.assertIn("RuntimeError", log_output)
        self.assertNotIn("private prompt", log_output)


if __name__ == "__main__":
    unittest.main()
