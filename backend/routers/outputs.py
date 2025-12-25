"""
Output file retrieval endpoints
"""

from pathlib import Path

from config import settings
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/outputs", tags=["outputs"])


@router.get("/{output_type}/{filename:path}")
async def get_output_file(output_type: str, filename: str):
    """
    Retrieve generated output files (charts, reports)

    Args:
        output_type: Type of output ('chart' or 'markdown')
        filename: Name of the file to retrieve

    Returns:
        File response
    """
    # Handle both full paths and filenames
    if filename.startswith("outputs/"):
        # Full path provided, extract just the filename
        filename = filename.split("/")[-1]

    file_path = settings.output_dir / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Output file not found: {filename} (looking in {settings.output_dir})",
        )

    # Determine media type based on file extension
    media_type = "text/markdown" if filename.endswith(".md") else "image/png"

    return FileResponse(path=file_path, filename=filename, media_type=media_type)


@router.get("/list")
async def list_outputs():
    """
    List all available output files for debugging

    Returns:
        List of output files
    """
    if not settings.output_dir.exists():
        return {"files": [], "directory": str(settings.output_dir), "exists": False}

    files = []
    for file_path in settings.output_dir.iterdir():
        if file_path.is_file():
            files.append(
                {
                    "name": file_path.name,
                    "path": str(file_path),
                    "size": file_path.stat().st_size,
                }
            )

    return {
        "files": files,
        "directory": str(settings.output_dir),
        "exists": True,
        "count": len(files),
    }
