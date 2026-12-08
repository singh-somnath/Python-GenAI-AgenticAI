import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import api


class FakeService:
    def __init__(self):
        self.history = []

    def ask(self, question):
        turn = {"question": question, "answer": "Found it.", "sources": []}
        self.history.append(turn)
        return turn

    def reset(self):
        self.history.clear()


class ApiTests(unittest.TestCase):
    def test_chat_history_and_reset(self):
        with patch.object(api, "RagService", FakeService):
            with TestClient(api.app) as client:
                self.assertEqual(client.get("/api/history").json(), [])
                turn = client.post("/api/chat", json={"question": " Test? "})
                self.assertEqual(turn.status_code, 200)
                self.assertEqual(turn.json()["question"], "Test?")
                self.assertEqual(len(client.get("/api/history").json()), 1)
                self.assertEqual(client.post("/api/reset").status_code, 200)
                self.assertEqual(client.get("/api/history").json(), [])
                blank = client.post("/api/chat", json={"question": "   "})
                self.assertEqual(blank.status_code, 422)


if __name__ == "__main__":
    unittest.main()
