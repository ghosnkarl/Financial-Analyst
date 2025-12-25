"""
Request models for API endpoints
"""

from typing import Optional

from pydantic import BaseModel


class QueryRequest(BaseModel):
    """Request model for querying the LLM"""

    query: str
    use_uploaded_file: bool = True
    file_id: Optional[str] = None  # Optional specific file ID to query
    filename: Optional[str] = None  # Deprecated: use file_id instead
