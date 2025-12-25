"""
Shared utility functions for all agents.
"""

import json
from typing import Any, Callable, Dict, Literal, Optional

from langchain_core.messages import AIMessage, BaseMessage


def create_retry_checker(
    max_retries: int = 3,
    repair_node: str = "repair",
    success_node: str = "end",
) -> Callable[[Dict[str, Any]], str]:
    """
    Create a retry checker function for conditional edges.

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        repair_node: Name of the repair/retry node
        success_node: Name of the success node (usually "end" or END)

    Returns:
        Function that checks state and returns next node name
    """

    def checker(state: Dict[str, Any]) -> str:
        if state.get("error") and state.get("retry_count", 0) < max_retries:
            return repair_node
        return success_node

    return checker


def increment_retry_count(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Increment the retry count in the state.

    Args:
        state: Agent state dictionary

    Returns:
        Updated state with incremented retry_count
    """
    state["retry_count"] = state.get("retry_count", 0) + 1
    return state


def cleanup_text(
    content: str, cleanup_tag: Literal["json", "markdown", "python"] = "json"
) -> str:
    """Clean up LLM responses that may contain markdown code blocks."""

    if f"```{cleanup_tag}" in content:
        text = content.split(f"```{cleanup_tag}")[1].split("```")[0].strip()
    elif "```" in content:
        text = content.split("```")[1].split("```")[0].strip()
    else:
        text = content.strip()

    return text


def parse_llm_json_response(response_content: str) -> Optional[Dict[str, Any]]:
    """
    Parse JSON from LLM response with cleanup.

    Args:
        response_content: Raw LLM response content
        error_prefix: Prefix for error messages

    Returns:
        Parsed JSON dict or None if parsing fails

    Raises:
        Exception: If JSON parsing fails
    """
    try:
        json_str = cleanup_text(response_content, cleanup_tag="json")
        return json.loads(json_str)
    except Exception as e:
        raise ValueError(f"Error Loading JSON: {str(e)}")


def parse_llm_code_response(
    response_content: str,
) -> str:
    """
    Extract code from LLM response with cleanup.

    Args:
        response_content: Raw LLM response content
        language: Programming language to extract

    Returns:
        Cleaned code string
    """
    return cleanup_text(response_content, cleanup_tag="python")


def add_message(state: Dict[str, Any], message: BaseMessage) -> Dict[str, Any]:
    """
    Add a message to the state's message list.

    Args:
        state: Agent state dictionary
        message: Message to add (AIMessage, HumanMessage, etc.)

    Returns:
        Updated state
    """
    if "messages" not in state:
        state["messages"] = []
    state["messages"].append(message)
    return state


def add_ai_message(state: Dict[str, Any], content: str) -> Dict[str, Any]:
    """
    Convenience function to add an AI message to state.

    Args:
        state: Agent state dictionary
        content: Message content

    Returns:
        Updated state
    """
    return add_message(state, AIMessage(content=content))
