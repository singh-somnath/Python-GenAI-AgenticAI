import unittest
from unittest.mock import patch

from src.llmResponse import (
    get_retrieval_query,
    get_session_history,
    record_exchange,
    reset_session,
)


class MemoryTests(unittest.TestCase):
    def test_follow_up_is_rewritten_using_recent_conversation(self):
        session = "test-follow-up"
        reset_session(session)
        record_exchange(session, "What is the leave policy?", "The policy describes leave.")
        with patch("src.llmResponse.basellm") as model:
            model.invoke.return_value.content = "What does the leave policy say about carry-forward?"
            query = get_retrieval_query("What about carry-forward?", session)
            prompt_text = "\n".join(message.content for message in model.invoke.call_args.args[0])
        self.assertEqual(query, "What does the leave policy say about carry-forward?")
        self.assertIn("What is the leave policy?", prompt_text)
        self.assertIn("What about carry-forward?", prompt_text)

        reset_session(session)
        self.assertEqual(get_retrieval_query("New topic", session), "New topic")

    def test_new_topic_does_not_inherit_previous_subject(self):
        session = "test-new-topic"
        reset_session(session)
        record_exchange(session, "What is the leave policy?", "The policy describes leave.")
        with patch("src.llmResponse.basellm") as model:
            model.invoke.return_value.content = "What is the travel policy?"
            query = get_retrieval_query("What is the travel policy?", session)
        self.assertEqual(query, "What is the travel policy?")
        reset_session(session)

    def test_not_found_turn_is_saved_and_reset(self):
        session = "test-not-found"
        reset_session(session)
        record_exchange(session, "Unknown question", "I could not find that information.")
        self.assertEqual(len(get_session_history(session).messages), 2)
        reset_session(session)
        self.assertEqual(get_session_history(session).messages, [])


if __name__ == "__main__":
    unittest.main()
