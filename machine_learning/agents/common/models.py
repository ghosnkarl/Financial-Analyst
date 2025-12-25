"""
Base state models for all agents.
"""

from typing import Annotated, TypedDict


class BaseAgentState(TypedDict):
    """Base state fields common to all agents."""

    messages: Annotated[list, "The conversation history"]
    error: str
    retry_count: int
    metadata: dict
