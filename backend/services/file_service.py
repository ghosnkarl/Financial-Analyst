"""
File service for handling CSV uploads, validation, and management
"""

import shutil
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from nanoid import generate
from config import settings
from fastapi import HTTPException, UploadFile
from services.db_service import DBService


class FileService:
    """Service for managing file uploads and operations"""

    def __init__(self):
        self.upload_dir = settings.upload_dir
        self.db_service = DBService()

    def validate_file_extension(self, filename: str) -> None:
        """Validate file has allowed extension"""
        if not filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        file_ext = Path(filename).suffix.lower()
        if file_ext not in settings.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Only {', '.join(settings.allowed_extensions)} files are allowed",
            )

    def generate_file_id(self) -> str:
        """Generate unique 10-character file ID"""
        return generate(size=10)

    def generate_id_based_filename(
        self, file_id: str, original_filename: str, suffix: str = ""
    ) -> str:
        """
        Generate filename based on ID

        Args:
            file_id: Unique file ID
            original_filename: Original filename (to get extension)
            suffix: Optional suffix (e.g., 'cleaned', 'report')

        Returns:
            Generated filename (e.g., 'a8f3k2m9.csv' or 'a8f3k2m9_cleaned.csv')
        """
        file_ext = Path(original_filename).suffix
        if suffix:
            return f"{file_id}_{suffix}{file_ext}"
        return f"{file_id}{file_ext}"

    async def save_uploaded_file(
        self, file: UploadFile
    ) -> Tuple[Path, str, str, pd.DataFrame]:
        """
        Save uploaded file to upload directory with ID-based naming

        Args:
            file: Uploaded file

        Returns:
            Tuple of (file_path, file_id, id_filename, dataframe)
        """
        self.validate_file_extension(file.filename)

        # Generate unique ID and filename
        file_id = self.generate_file_id()
        id_filename = self.generate_id_based_filename(file_id, file.filename)
        file_path = self.upload_dir / id_filename

        print(f"💾 Saving file to: {file_path} (ID: {file_id})")

        # Save uploaded file
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Validate CSV
        df = self.validate_csv(file_path)

        # Create database record
        self.db_service.create_file_record(
            file_id=file_id,
            original_filename=file.filename,
            file_path=str(file_path),
            file_size=file_path.stat().st_size,
            row_count=len(df),
            column_count=len(df.columns),
            columns_json=json.dumps(list(df.columns)),
            status="uploaded",
        )

        return file_path, file_id, id_filename, df

    def validate_csv(self, file_path: Path) -> pd.DataFrame:
        """
        Validate CSV file can be read and return DataFrame

        Args:
            file_path: Path to CSV file

        Returns:
            Validated DataFrame

        Raises:
            HTTPException: If CSV is invalid or empty
        """
        print("📊 Validating CSV format...")

        try:
            # First attempt: standard read
            df = pd.read_csv(file_path)
        except pd.errors.ParserError as e:
            print("⚠️  Standard parsing failed, trying lenient mode...")
            # Second attempt: skip bad lines and try to parse
            try:
                df = pd.read_csv(file_path, on_bad_lines="skip")
                print("⚠️  Some malformed rows were skipped during parsing")
            except Exception:
                # Third attempt: auto-detect separator and try again
                print("⚠️  Trying to auto-detect format...")
                try:
                    df = pd.read_csv(
                        file_path, sep=None, engine="python", on_bad_lines="skip"
                    )
                except Exception as final_error:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid CSV file format: {str(final_error)}",
                    )

        if df.empty:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty")

        print(f"✅ CSV valid - {len(df)} rows, {len(df.columns)} columns")
        return df

    def get_current_file_path(self) -> Optional[str]:
        """
        Get current file path (cleaned if available, otherwise original)
        Returns path of most recent file
        """
        file_record = self.db_service.get_most_recent_file()
        if not file_record:
            return None

        # If file has been cleaned, get the cleaned file path
        if file_record.status == "cleaned":
            file_with_rels = self.db_service.get_file_with_relationships(file_record.id)
            if file_with_rels.get("cleaned"):
                return file_with_rels["cleaned"]["file_path"]

        return file_record.file_path

    def check_file_exists(self, file_id: Optional[str] = None) -> str:
        """
        Check if file exists, raise exception if not

        Args:
            file_id: Optional file ID to check. If None, checks most recent file.

        Returns:
            File path

        Raises:
            HTTPException if file not found
        """
        if file_id:
            file_record = self.db_service.get_file_by_id(file_id)
        else:
            file_record = self.db_service.get_most_recent_file()

        if not file_record:
            raise HTTPException(
                status_code=400,
                detail="No file uploaded. Please upload a CSV file first.",
            )

        file_path = Path(file_record.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Uploaded file not found. Please re-upload the file.",
            )

        return str(file_path)

    def get_current_file_info(self) -> Dict:
        """Get information about the currently uploaded file"""
        file_record = self.db_service.get_most_recent_file()

        if not file_record:
            return {"status": "no_file", "message": "No file currently uploaded"}

        file_path = Path(file_record.file_path)

        if not file_path.exists():
            return {
                "status": "file_missing",
                "message": "Previously uploaded file not found",
            }

        # Get file metadata from database
        columns = json.loads(file_record.columns_json) if file_record.columns_json else []

        return {
            "status": "active",
            "file_id": file_record.id,
            "filename": file_record.original_filename,
            "row_count": file_record.row_count,
            "columns": columns,
            "upload_time": file_record.created_at.isoformat(),
        }

    def delete_file(self, file_id: str) -> None:
        """
        Delete file by ID (from database and filesystem)

        Args:
            file_id: File ID to delete
        """
        # Get file with relationships
        file_with_rels = self.db_service.get_file_with_relationships(file_id)

        if not file_with_rels:
            raise HTTPException(status_code=404, detail="File not found")

        # Collect all file IDs to delete
        file_ids_to_delete = [file_id]

        # Delete original file
        file_path = Path(file_with_rels["file_path"])
        if file_path.exists():
            file_path.unlink()
            print(f"🗑️  Deleted file: {file_path}")

        # Delete cleaned file if exists
        if file_with_rels.get("cleaned"):
            cleaned_id = file_with_rels["cleaned"]["id"]
            file_ids_to_delete.append(cleaned_id)
            cleaned_path = Path(file_with_rels["cleaned"]["file_path"])
            if cleaned_path.exists():
                cleaned_path.unlink()
                print(f"🗑️  Deleted cleaned file: {cleaned_path}")

            # Check if cleaned file has a report
            if file_with_rels.get("report"):
                report_id = file_with_rels["report"]["id"]
                file_ids_to_delete.append(report_id)
                report_path = Path(file_with_rels["report"]["file_path"])
                if report_path.exists():
                    report_path.unlink()
                    print(f"🗑️  Deleted report file: {report_path}")

        # Delete all file records from database (in reverse order to handle foreign keys)
        for fid in reversed(file_ids_to_delete):
            self.db_service.delete_file_record(fid)
            print(f"✅ Deleted {fid} from database")

    def delete_current_file(self) -> None:
        """Delete the most recent file"""
        file_record = self.db_service.get_most_recent_file()
        if not file_record:
            raise HTTPException(status_code=404, detail="No file to delete")

        self.delete_file(file_record.id)

    def list_transaction_files(self) -> List[Dict]:
        """
        List all transaction CSV files with relationships from database

        Returns:
            List of transaction file groups
        """
        # Get all files from database
        files = self.db_service.list_files(limit=100)

        transactions = []

        for file_record in files:
            # Only include original uploaded files (not cleaned or report files)
            if "_cleaned" in file_record.id or "_report" in file_record.id:
                continue

            # Get relationships for this file
            file_with_rels = self.db_service.get_file_with_relationships(file_record.id)

            transaction_data = {
                "id": file_record.id,
                "original_file": file_record.original_filename,
                "original_uploaded_at": file_record.created_at.isoformat(),
                "cleaned_file": None,
                "cleaned_at": None,
            }

            # Add cleaned file info if available
            if file_with_rels.get("cleaned"):
                cleaned_info = file_with_rels["cleaned"]
                transaction_data["cleaned_file"] = cleaned_info["original_filename"]
                transaction_data["cleaned_at"] = cleaned_info["created_at"].isoformat()

            transactions.append(transaction_data)

        return transactions
