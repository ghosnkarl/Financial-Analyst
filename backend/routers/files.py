"""
File upload and management endpoints
"""

from datetime import datetime
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from services import FileService, MLService

router = APIRouter(prefix="", tags=["files"])

# Initialize services
file_service = FileService()
ml_service = MLService()


@router.post("/upload")
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload a CSV file for analysis

    Args:
        file: CSV file upload

    Returns:
        Success message with file metadata
    """
    print(
        f"📤 Upload request received - Filename: {file.filename}, Content-Type: {file.content_type}"
    )

    try:
        # Save and validate file (now returns file_id)
        file_path, file_id, id_filename, df = await file_service.save_uploaded_file(
            file
        )

        return {
            "status": "success",
            "message": "File uploaded successfully",
            "file_id": file_id,  # Short ID (e.g., 'a8f3k2m9')
            "filename": file.filename,  # Original filename
            "saved_as": id_filename,  # ID-based filename on disk
            "row_count": len(df),
            "columns": list(df.columns),
            "is_cleaned": False,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.post("/clean")
async def clean_data(file_id: str = None):
    """
    Clean the uploaded CSV file using the cleaning agent

    Args:
        file_id: Optional file ID to clean. If not provided, cleans most recent file.

    Returns:
        Cleaned file information
    """
    try:
        # Get file from database
        if file_id:
            file_record = file_service.db_service.get_file_by_id(file_id)
            if not file_record:
                raise HTTPException(status_code=404, detail=f"File {file_id} not found")
        else:
            file_record = file_service.db_service.get_most_recent_file()
            if not file_record:
                raise HTTPException(status_code=400, detail="No file uploaded")

        file_path = Path(file_record.file_path)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found on disk")

        # Generate cleaned filename using SAME ID (no new timestamp!)
        cleaned_filename = file_service.generate_id_based_filename(
            file_record.id, file_record.original_filename, suffix="cleaned"
        )
        cleaned_file_path = file_service.upload_dir / cleaned_filename

        print(f"🧹 Cleaning file: {file_record.original_filename} (ID: {file_record.id})")

        # Run cleaning
        result = ml_service.clean_csv_file(
            input_file=str(file_path), output_file=str(cleaned_file_path)
        )

        # Load cleaned data to get metadata
        df = pd.read_csv(cleaned_file_path)

        # Create database record for cleaned file
        import json
        cleaned_file_id = f"{file_record.id}_cleaned"
        cleaned_record = file_service.db_service.create_file_record(
            file_id=cleaned_file_id,
            original_filename=f"{file_record.original_filename} (cleaned)",
            file_path=str(cleaned_file_path),
            file_size=cleaned_file_path.stat().st_size,
            row_count=len(df),
            column_count=len(df.columns),
            columns_json=json.dumps(list(df.columns)),
            status="cleaned",
        )

        # Create relationship between original and cleaned file
        file_service.db_service.create_file_relationship(
            parent_file_id=file_record.id,
            child_file_id=cleaned_record.id,
            relationship_type="cleaned",
        )

        # Update parent file status
        file_service.db_service.update_file_status(file_record.id, "cleaned")

        print(f"✅ Cleaning complete: {cleaned_filename}")

        return {
            "status": "success",
            "message": "Data cleaned successfully",
            "file_id": file_record.id,  # Same ID as original
            "filename": cleaned_filename,
            "row_count": len(df),
            "columns": list(df.columns),
            "validation_results": result["validation_results"],
            "is_cleaned": True,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error during cleaning: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error cleaning data: {str(e)}")


@router.get("/files/current")
async def get_current_file():
    """
    Get information about the currently uploaded file

    Returns:
        Current file metadata
    """
    return file_service.get_current_file_info()


@router.delete("/files/current")
async def delete_current_file():
    """
    Delete the currently uploaded file

    Returns:
        Success message
    """
    file_service.delete_current_file()
    return {"status": "success", "message": "File deleted successfully"}


@router.delete("/files/{file_id}")
async def delete_file(file_id: str):
    """
    Delete a specific file by ID (including all related files)

    Args:
        file_id: The file ID to delete

    Returns:
        Success message
    """
    try:
        file_service.delete_file(file_id)
        return {"status": "success", "message": f"File {file_id} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")
