"""
Query endpoints for LLM and ML workflow
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from models import QueryRequest, QueryResponse
from services import FileService, MLService

router = APIRouter(prefix="/query", tags=["query"])

# Initialize services
file_service = FileService()
ml_service = MLService()


@router.post("/", response_model=QueryResponse)
async def query_data(request: QueryRequest):
    """
    Query the uploaded data using the LLM and ML workflow

    Args:
        request: Query request with user question

    Returns:
        Analysis results from the ML workflow
    """
    try:
        # Check if file is uploaded and load data
        if request.use_uploaded_file:
            # Priority: file_id > filename (for backward compatibility) > most recent file
            if request.file_id:
                # Get file by ID from database
                file_record = file_service.db_service.get_file_by_id(request.file_id)
                if not file_record:
                    raise HTTPException(
                        status_code=404,
                        detail=f"File '{request.file_id}' not found.",
                    )

                # Get the cleaned file if available, otherwise use original
                file_with_rels = file_service.db_service.get_file_with_relationships(request.file_id)
                if file_with_rels.get("cleaned"):
                    file_path = file_with_rels["cleaned"]["file_path"]
                else:
                    file_path = file_record.file_path

            elif request.filename:
                # Backward compatibility: support filename
                file_path = file_service.upload_dir / request.filename
                if not file_path.exists():
                    raise HTTPException(
                        status_code=404,
                        detail=f"File '{request.filename}' not found.",
                    )
            else:
                # Use most recent file from database
                file_record = file_service.db_service.get_most_recent_file()
                if not file_record:
                    raise HTTPException(
                        status_code=400,
                        detail="No file uploaded. Please upload a CSV file first.",
                    )

                # Get the cleaned file if available
                file_with_rels = file_service.db_service.get_file_with_relationships(file_record.id)
                if file_with_rels.get("cleaned"):
                    file_path = file_with_rels["cleaned"]["file_path"]
                else:
                    file_path = file_record.file_path

            # Verify file exists on disk
            if not Path(file_path).exists():
                raise HTTPException(
                    status_code=404,
                    detail="File not found on disk. Please re-upload the file.",
                )

            # Load CSV data
            financial_data = ml_service.load_csv_as_dict(str(file_path))
        else:
            # Use default data if available
            financial_data = {}

        # Process query through ML workflow
        result = ml_service.query_financial_data(request.query, financial_data)

        return QueryResponse(
            query=result["query"],
            classification=result["classification"],
            outputs=result["outputs"],
            status=result["status"],
            error=result.get("error", ""),
            messages=result["messages"],
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")
