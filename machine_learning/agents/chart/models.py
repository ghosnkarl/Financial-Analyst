"""
Data models and state definitions for the Chart Generation Agent
"""

from typing import Annotated, TypedDict


class ChartState(TypedDict):
    """Enhanced state for the chart generation agent"""

    messages: Annotated[list, "The conversation history"]
    chart_request: str
    chart_type: str
    chart_data_full: dict
    chart_data_metadata: dict
    chart_params: dict
    code: str
    output_path: str
    image_path: str
    error: str
    retry_count: int
    metadata: dict
