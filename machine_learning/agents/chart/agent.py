"""
Chart Generation Agent using LangGraph
"""

import matplotlib
from langgraph.graph import END, StateGraph

from ..common import create_retry_checker
from .models import ChartState
from .nodes import (
    analyze_request,
    execute_visualization,
    prepare_data,
    repair_code,
    synthesize_code,
)

matplotlib.use("Agg")

# Create retry checker for this agent
should_retry_execution = create_retry_checker(
    max_retries=3, repair_node="repair", success_node="end"
)


def create_agent():
    """Create the chart generation agent."""

    workflow = StateGraph(ChartState)

    # Add nodes
    workflow.add_node("analyze", analyze_request)
    workflow.add_node("prepare_data", prepare_data)
    workflow.add_node("synthesize", synthesize_code)
    workflow.add_node("execute", execute_visualization)
    workflow.add_node("repair", repair_code)

    # Set entry point
    workflow.set_entry_point("analyze")

    # Add edges
    workflow.add_edge("analyze", "prepare_data")
    workflow.add_edge("prepare_data", "synthesize")
    workflow.add_edge("synthesize", "execute")

    # Conditional edges
    workflow.add_conditional_edges(
        "execute", should_retry_execution, {"repair": "repair", "end": END}
    )

    workflow.add_edge("repair", "execute")

    return workflow.compile()


class ChartAgent:
    """Advanced Matplotlib Chart Generation Agent"""

    def __init__(self):
        self.graph = create_agent()

    def generate_chart(self, chart_request: str, chart_data: dict) -> ChartState:
        """Generate chart based on request and data."""
        initial_state: ChartState = {
            "messages": [],
            "chart_request": chart_request,
            "chart_type": "",
            "chart_data_full": chart_data,
            "chart_data_metadata": {},
            "chart_params": {},
            "code": "",
            "output_path": "",
            "image_path": "",
            "error": "",
            "retry_count": 0,
            "metadata": {},
        }

        final_state = self.graph.invoke(initial_state)
        return final_state
