"""OpenRouter LLM client integration using LangChain ChatOpenAI."""
import os
from typing import Optional, Any
from dotenv import load_dotenv

# Ensure environment variables from .env are loaded
load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def get_llm(
    model: Optional[str] = None,
    temperature: float = 0.2,
    **kwargs: Any
):
    """
    Create and return a ChatOpenAI instance configured for OpenRouter.

    Args:
        model: Optional model override. Defaults to OPENROUTER_MODEL from environment.
        temperature: Sampling temperature for response generation.
        **kwargs: Additional parameters passed to ChatOpenAI.

    Returns:
        ChatOpenAI: Configured LLM client instance for OpenRouter.

    Raises:
        ValueError: If OPENROUTER_API_KEY or OPENROUTER_MODEL is missing or invalid.
    """
    # Import inside function to allow graceful module loading
    from langchain_openai import ChatOpenAI
    from utils.helpers import get_env_or_secret

    api_key = get_env_or_secret("OPENROUTER_API_KEY")
    if not api_key or api_key.strip() == "" or api_key.strip() == "your_openrouter_api_key":
        raise ValueError(
            "Missing or unconfigured OPENROUTER_API_KEY. "
            "Please add a valid OpenRouter API key to your .env file or Streamlit Secrets."
        )

    selected_model = model or get_env_or_secret("OPENROUTER_MODEL")
    if not selected_model or selected_model.strip() == "" or selected_model.strip() == "your_model_name":
        raise ValueError(
            "Missing or unconfigured OPENROUTER_MODEL. "
            "Please specify a model name (e.g., 'openai/gpt-4o-mini') in your .env file or Streamlit Secrets."
        )

    request_timeout = kwargs.pop("timeout", 30.0)
    max_retries = kwargs.pop("max_retries", 2)
    max_tokens = kwargs.pop("max_tokens", None)
    if max_tokens is None:
        env_max = os.getenv("OPENROUTER_MAX_TOKENS", "2048").strip()
        try:
            max_tokens = int(env_max)
        except ValueError:
            max_tokens = 2048

    return ChatOpenAI(
        model=selected_model.strip(),
        api_key=api_key.strip(),
        base_url=OPENROUTER_BASE_URL,
        temperature=temperature,
        timeout=request_timeout,
        max_retries=max_retries,
        max_tokens=max_tokens,
        default_headers={
            "HTTP-Referer": "https://github.com/agentic-learning-coach",
            "X-Title": "Agentic AI Learning Coach",
        },
        **kwargs
    )
