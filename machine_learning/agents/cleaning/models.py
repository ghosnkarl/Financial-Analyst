"""
Data models and state definitions for the Financial Data Cleaning Agent
"""

from typing import Annotated, Literal, Optional, TypedDict

import pandas as pd
from pydantic import BaseModel, Field


class RequiredColumnsModel(BaseModel):
    """Schema definition for the required columns in the cleaned financial data"""

    date: str = Field(..., description="Transaction date in YYYY-MM-DD format")
    description: str = Field(..., description="Short description of the transaction")
    amount: float = Field(..., description="Transaction amount (always positive)")
    transaction_type: Literal["income", "expense"] = Field(
        ..., description="Either 'income' or 'expense'"
    )
    merchant: str = Field(..., description="Merchant/payee name")
    account: str = Field(..., description="Account name")
    category: str = Field(..., description="Transaction category")


REQUIRED_COLUMNS = list(RequiredColumnsModel.model_fields.keys())


class CleaningState(TypedDict):
    """State for the data cleaning agent workflow"""

    messages: Annotated[list, "The conversation history"]
    input_file: str
    output_file: str
    raw_data: pd.DataFrame
    preview_data: dict
    column_mapping: dict
    transformation_code: str
    cleaned_data: Optional[pd.DataFrame]
    validation_results: dict
    error: str
    retry_count: int
    metadata: dict
