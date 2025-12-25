"""
Data models and state definitions for the Chat Agent
"""

from typing import TypedDict


class ChatState(TypedDict):
    """State for the chat agent"""

    user_query: str  # User's natural language question
    query_context: dict  # Parsed query requirements (intent, filters, metrics)
    data_full: dict  # Complete financial dataset
    analysis_summary: dict  # Data analysis results
    chat_response: str  # Final natural language response
