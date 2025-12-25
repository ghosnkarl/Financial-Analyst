"""
State model for the Financial Summary Agent.
"""

from typing import Annotated, TypedDict


class FinancialSummaryState(TypedDict):
    """State for the financial summary agent"""

    messages: Annotated[list, "The conversation history"]
    user_query: str
    query_type: str  # "summary", "list", "analysis", "comparison"
    data_full: dict  # Complete dataset
    analysis_result: dict  # Analyzed data results
    markdown_content: str  # Generated markdown
    output_path: str
    error: str
    retry_count: int
    metadata: dict
