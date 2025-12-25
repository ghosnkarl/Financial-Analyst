"""
Transaction file listing endpoints
"""

from fastapi import APIRouter
from services import FileService

router = APIRouter(prefix="/transactions", tags=["transactions"])

# Initialize service
file_service = FileService()


@router.get("/list")
async def list_transactions():
    """
    List all transaction CSV files from the uploads folder

    Returns:
        List of transactions with original and cleaned file information
    """
    transactions = file_service.list_transaction_files()
    return {"transactions": transactions, "count": len(transactions)}
