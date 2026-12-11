"""Test settings validation, environment overrides, and secret redaction."""

import unittest
from unittest.mock import patch

from pydantic import ValidationError

from backend.settings import Settings


class SettingsTests(unittest.TestCase):
    """Exercise validation and environment loading for backend settings."""

    def test_environment_values_override_defaults_and_secret_is_masked(self):
        """Check environment overrides apply and API keys stay masked in repr."""
        with patch.dict(
            "os.environ",
            {
                "OPENAI_API_KEY": "test-secret-value",
                "RAG_CHAT_MODEL": "test-chat-model",
                "RAG_MAX_HISTORY_TURNS": "5",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

        self.assertEqual(settings.chat_model, "test-chat-model")
        self.assertEqual(settings.max_history_turns, 5)
        self.assertNotIn("test-secret-value", repr(settings.openai_api_key))
        self.assertEqual(settings.openai_api_key.get_secret_value(), "test-secret-value")

    def test_invalid_chunk_overlap_is_rejected(self):
        """Check settings reject chunk overlap equal to the chunk size."""
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, chunk_size=100, chunk_overlap=100)


if __name__ == "__main__":
    unittest.main()
