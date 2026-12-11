"""Test question rewriting and context built from browser-supplied turns."""

import unittest
from unittest.mock import patch

from backend.llmResponse import TurnAnalysis, analyze_turn, format_recent_history


class MemoryTests(unittest.TestCase):
    """Exercise request-scoped chat context without server-side session memory."""

    def test_follow_up_uses_history_supplied_by_the_browser(self):
        """Verify a follow-up rewrite receives the selected chat's recent turns."""
        history = [{
            "question": "What is the leave policy?",
            "answer": "The policy describes leave.",
        }]
        with patch("backend.llmResponse.base_llm") as model:
            model.with_structured_output.return_value.invoke.return_value = TurnAnalysis(
                intent="document_question",
                search_query="What does the leave policy say about carry-forward?",
            )
            result = analyze_turn("What about carry-forward?", history)
            prompt_text = "\n".join(
                message.content
                for message in model.with_structured_output.return_value.invoke.call_args.args[0]
            )

        self.assertEqual(result["search_query"], "What does the leave policy say about carry-forward?")
        self.assertIn("What is the leave policy?", prompt_text)
        self.assertIn("What about carry-forward?", prompt_text)

    def test_new_topic_can_be_rewritten_without_prior_history(self):
        """Verify a new chat sends no unrelated conversation history to rewriting."""
        with patch("backend.llmResponse.base_llm") as model:
            model.with_structured_output.return_value.invoke.return_value = TurnAnalysis(
                intent="document_question", search_query="What is the travel policy?"
            )
            result = analyze_turn("What is the travel policy?", [])
            prompt_text = "\n".join(
                message.content
                for message in model.with_structured_output.return_value.invoke.call_args.args[0]
            )

        self.assertEqual(result["search_query"], "What is the travel policy?")
        self.assertNotIn("leave policy", prompt_text)

    def test_standalone_greeting_gets_a_conversational_reply(self):
        """Verify standalone courtesies still take the greeting intent path."""
        with patch("backend.llmResponse.base_llm") as model:
            model.with_structured_output.return_value.invoke.return_value = TurnAnalysis(
                intent="greeting", reply="Hello! How can I help with your documents?"
            )
            result = analyze_turn("Hello", [])

        self.assertEqual(result["intent"], "greeting")
        self.assertEqual(result["reply"], "Hello! How can I help with your documents?")

    def test_history_formatter_keeps_only_configured_recent_messages(self):
        """Verify old turns are excluded when constructing prompt history."""
        history = [
            {"question": "Old question", "answer": "Old answer"},
            {"question": "Recent question", "answer": "Recent answer"},
            {"question": "Current follow up", "answer": ""},
        ]

        formatted = format_recent_history(history)

        self.assertNotIn("Old question", formatted)
        self.assertNotIn("Old answer", formatted)
        self.assertIn("Recent question", formatted)
        self.assertIn("Current follow up", formatted)


if __name__ == "__main__":
    unittest.main()
