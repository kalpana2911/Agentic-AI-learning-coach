"""Unit tests for OpenRouter LLM integration."""
import os
import unittest
from unittest.mock import patch


class TestLLMIntegration(unittest.TestCase):
    """Test suite for OpenRouter LLM initialization and configuration."""

    def test_import_get_llm(self):
        """Test that get_llm can be successfully imported from utils.llm."""
        try:
            from utils.llm import get_llm
            self.assertTrue(callable(get_llm), "get_llm should be a callable function")
        except ImportError as e:
            self.fail(f"Failed to import get_llm: {e}")

    @patch.dict(os.environ, {
        "OPENROUTER_API_KEY": "sk-or-v1-dummytestkey1234567890",
        "OPENROUTER_MODEL": "openai/gpt-4o-mini"
    })
    def test_get_llm_configuration(self):
        """Test that get_llm initializes ChatOpenAI with correct OpenRouter settings."""
        from utils.llm import get_llm, OPENROUTER_BASE_URL

        llm = get_llm()
        
        # Verify model name
        self.assertEqual(llm.model_name, "openai/gpt-4o-mini")
        
        # Verify base URL points to OpenRouter
        self.assertEqual(str(llm.openai_api_base).rstrip("/"), OPENROUTER_BASE_URL.rstrip("/"))
        
        # Verify custom headers
        headers = getattr(llm, "default_headers", {}) or {}
        self.assertIn("HTTP-Referer", headers)
        self.assertIn("X-Title", headers)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "", "OPENROUTER_MODEL": "openai/gpt-4o-mini"})
    def test_missing_api_key_raises_error(self):
        """Test that missing API key raises a clear ValueError."""
        from utils.llm import get_llm
        with self.assertRaises(ValueError) as ctx:
            get_llm()
        self.assertIn("OPENROUTER_API_KEY", str(ctx.exception))

    @patch.dict(os.environ, {
        "OPENROUTER_API_KEY": "your_openrouter_api_key",
        "OPENROUTER_MODEL": "openai/gpt-4o-mini"
    })
    def test_placeholder_api_key_raises_error(self):
        """Test that template placeholder API key raises a clear ValueError."""
        from utils.llm import get_llm
        with self.assertRaises(ValueError) as ctx:
            get_llm()
        self.assertIn("OPENROUTER_API_KEY", str(ctx.exception))

    @patch.dict(os.environ, {
        "OPENROUTER_API_KEY": "sk-or-v1-dummytestkey1234567890",
        "OPENROUTER_MODEL": ""
    })
    def test_missing_model_raises_error(self):
        """Test that missing model raises a clear ValueError."""
        from utils.llm import get_llm
        with self.assertRaises(ValueError) as ctx:
            get_llm()
        self.assertIn("OPENROUTER_MODEL", str(ctx.exception))

    def test_api_key_not_exposed_in_string_repr(self):
        """Ensure sensitive API keys are never printed in cleartext representations."""
        from utils.llm import get_llm
        with patch.dict(os.environ, {
            "OPENROUTER_API_KEY": "sk-or-v1-secret_value_must_be_masked",
            "OPENROUTER_MODEL": "openai/gpt-4o-mini"
        }):
            llm = get_llm()
            repr_str = repr(llm)
            # Standard ChatOpenAI masks SecretStr as '**********'
            self.assertNotIn("secret_value_must_be_masked", repr_str)


# Optional live integration test (skipped unless explicitly enabled via env var)
class TestLiveOpenRouterIntegration(unittest.TestCase):
    """Live API integration test against OpenRouter."""

    @unittest.skipUnless(
        os.getenv("RUN_OPENROUTER_LIVE_TEST", "false").lower() == "true",
        "Skipping live OpenRouter API call. Set RUN_OPENROUTER_LIVE_TEST=true to enable."
    )
    def test_live_openrouter_invocation(self):
        """Verify real OpenRouter API invocation when explicitly enabled."""
        from utils.llm import get_llm
        llm = get_llm()
        response = llm.invoke("Reply with the word 'READY' and nothing else.")
        self.assertIsNotNone(response.content)
        self.assertTrue(len(response.content.strip()) > 0)


if __name__ == "__main__":
    unittest.main()
