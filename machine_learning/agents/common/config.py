"""
Centralized LLM configuration for all agents.
"""

import os
from typing import Optional

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load environment variables once
load_dotenv()


class LLMConfig:
    """Configuration for LLM models."""

    def __init__(self):
        self.api_key = os.getenv("API_KEY", "")
        self.llm_model = os.getenv("CHAT_MODEL", "")
        self.coder_model = os.getenv("CODER_MODEL", "")
        self.model_url = os.getenv("LLM_URL", "")


# Global config instance
_config = LLMConfig()


def get_config() -> LLMConfig:
    """Get the global LLM configuration."""
    return _config


def get_llm(model: Optional[str] = None) -> ChatOpenAI:
    """
    Create a ChatOpenAI instance for general LLM tasks.

    Args:
        model: Override the default LLM model

    Returns:
        Configured ChatOpenAI instance
    """
    config = get_config()
    return ChatOpenAI(
        model=model or config.llm_model,
        base_url=config.model_url,
        api_key=config.api_key,
    )


def get_coder_llm(model: Optional[str] = None) -> ChatOpenAI:
    """
    Create a ChatOpenAI instance for code generation tasks.

    Args:
        model: Override the default coder model

    Returns:
        Configured ChatOpenAI instance
    """
    config = get_config()
    return ChatOpenAI(
        model=model or config.coder_model,
        base_url=config.model_url,
        api_key=config.api_key,
    )
