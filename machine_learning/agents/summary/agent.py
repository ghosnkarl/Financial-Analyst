"""
Financial Summary Agent with Markdown Document Generation
"""

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

from ..common import create_retry_checker
from .models import FinancialSummaryState
from .nodes import (
    analyze_query,
    generate_markdown,
    process_data,
    retry_generation,
    save_markdown,
)

# Create retry checker for this agent
should_retry_save = create_retry_checker(
    max_retries=3, repair_node="retry", success_node="end"
)


def create_financial_summary_agent():
    """Create the financial summary agent."""

    workflow = StateGraph(FinancialSummaryState)

    # Add nodes
    workflow.add_node("analyze_query", analyze_query)
    workflow.add_node("process_data", process_data)
    workflow.add_node("generate_markdown", generate_markdown)
    workflow.add_node("save_markdown", save_markdown)
    workflow.add_node("retry", retry_generation)

    # Set entry point
    workflow.set_entry_point("analyze_query")

    # Add edges
    workflow.add_edge("analyze_query", "process_data")
    workflow.add_edge("process_data", "generate_markdown")
    workflow.add_edge("generate_markdown", "save_markdown")

    # Conditional edges
    workflow.add_conditional_edges(
        "save_markdown", should_retry_save, {"retry": "retry", "end": END}
    )

    workflow.add_edge("retry", "save_markdown")

    return workflow.compile()


class FinancialSummaryAgent:
    """High-level interface for the financial summary agent."""

    def __init__(self):
        self.agent = create_financial_summary_agent()

    def generate(self, query: str, financial_data: dict) -> dict:
        """
        Generate a financial summary markdown document from a natural language query.

        Args:
            query: User's financial query (e.g., "Give me a summary of my finances")
            financial_data: Dictionary with financial transaction data

        Returns:
            Result dictionary with status and metadata
        """
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "user_query": query,
            "query_type": "",
            "data_full": financial_data,
            "analysis_result": {},
            "markdown_content": "",
            "output_path": "",
            "error": "",
            "retry_count": 0,
            "metadata": {},
        }

        final_state = self.agent.invoke(initial_state)

        return {
            "status": (
                "success"
                if final_state["output_path"] and not final_state["error"]
                else "failed"
            ),
            "output_path": final_state["output_path"],
            "query_type": final_state["query_type"],
            "markdown_content": final_state["markdown_content"],
            "error": final_state["error"],
            "messages": [msg.content for msg in final_state["messages"]],
            "metadata": final_state["metadata"],
            "analysis_summary": final_state["analysis_result"],
        }
