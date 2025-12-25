"""
Response models for API endpoints
"""

from pydantic import BaseModel


class QueryResponse(BaseModel):
    """Response model for query results"""

    query: str
    classification: dict
    outputs: dict
    status: str
    error: str
    messages: list
