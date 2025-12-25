"""
Chat Agent for Conversational Financial Q&A
"""

from langgraph.graph import END, StateGraph

from .models import ChatState
from .nodes import analyze_data, analyze_question, generate_response


def create_chat_agent():
    """Create the chat agent graph."""
    workflow = StateGraph(ChatState)

    # Add nodes
    workflow.add_node("analyze_question", analyze_question)
    workflow.add_node("analyze_data", analyze_data)
    workflow.add_node("generate_response", generate_response)

    # Build linear pipeline
    workflow.set_entry_point("analyze_question")
    workflow.add_edge("analyze_question", "analyze_data")
    workflow.add_edge("analyze_data", "generate_response")
    workflow.add_edge("generate_response", END)

    return workflow.compile()


class ChatAgent:
    """Conversational agent for financial data Q&A"""

    def __init__(self):
        self.agent = create_chat_agent()

    def answer_question(self, query: str, financial_data: dict) -> dict:
        """
        Answer a financial question using conversational AI.

        Args:
            query: User's natural language question
            financial_data: Dictionary with financial transaction data

        Returns:
            Result dictionary with chat response and metadata
        """
        initial_state: ChatState = {
            "user_query": query,
            "query_context": {},
            "data_full": financial_data,
            "analysis_summary": {},
            "chat_response": "",
        }

        final_state = self.agent.invoke(initial_state)

        return {
            "status": "success" if final_state["chat_response"] else "failed",
            "response": final_state["chat_response"],
            "query_context": final_state["query_context"],
            "analysis_summary": final_state["analysis_summary"],
        }
