"""
Financial Data Cleaning Agent - Graph construction and main agent class
"""

from pathlib import Path
from typing import Optional

from agents.cleaning.models import CleaningState
from agents.cleaning.nodes import (
    analyze_structure,
    execute_transformation,
    generate_transformation_code,
    load_csv,
    repair_transformation_code,
    save_output,
    validate_output,
)
from langgraph.graph import END, StateGraph

from ..common import create_retry_checker

# Create retry checker for this agent
should_retry_transformation = create_retry_checker(
    max_retries=3, repair_node="repair", success_node="validate"
)


def create_cleaning_agent():
    """Create the data cleaning agent workflow."""

    workflow = StateGraph(CleaningState)

    # Add nodes
    workflow.add_node("load", load_csv)
    workflow.add_node("analyze", analyze_structure)
    workflow.add_node("generate", generate_transformation_code)
    workflow.add_node("execute", execute_transformation)
    workflow.add_node("repair", repair_transformation_code)
    workflow.add_node("validate", validate_output)
    workflow.add_node("save", save_output)

    # Set entry point
    workflow.set_entry_point("load")

    # Add edges
    workflow.add_edge("load", "analyze")
    workflow.add_edge("analyze", "generate")
    workflow.add_edge("generate", "execute")

    # Conditional edge for retry logic
    workflow.add_conditional_edges(
        "execute",
        should_retry_transformation,
        {"repair": "repair", "validate": "validate"},
    )

    workflow.add_edge("repair", "execute")
    workflow.add_edge("validate", "save")
    workflow.add_edge("save", END)

    return workflow.compile()


class FinancialDataCleaner:
    """Financial Data Cleaning Agent"""

    def __init__(self):
        self.graph = create_cleaning_agent()

    def clean_csv(self, input_file: str, output_file: Optional[str] = None) -> dict:
        """
        Clean a financial CSV file.

        Args:
            input_file: Path to input CSV file
            output_file: Path to output CSV file (optional)

        Returns:
            Dictionary with success status, output file path, validation results, and errors
        """

        if output_file is None:
            input_path = Path(input_file)
            output_file = str(
                input_path.parent / f"{input_path.stem}_cleaned{input_path.suffix}"
            )

        initial_state: CleaningState = {
            "messages": [],
            "input_file": input_file,
            "output_file": output_file,
            "raw_data": None,
            "preview_data": {},
            "column_mapping": {},
            "transformation_code": "",
            "cleaned_data": None,
            "validation_results": {},
            "error": "",
            "retry_count": 0,
            "metadata": {},
        }

        final_state = self.graph.invoke(initial_state)

        return {
            "success": final_state["validation_results"].get("is_valid", False),
            "output_file": output_file,
            "validation_results": final_state["validation_results"],
            "error": final_state.get("error", ""),
        }
