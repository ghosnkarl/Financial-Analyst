"""
Database service for file management CRUD operations
"""

import json
from datetime import datetime
from typing import Optional, List, Dict
from sqlalchemy.orm import Session, joinedload
from database.models import File, FileRelationship, FileMetadata
from database.session import SessionLocal


class DBService:
    """Database service for file operations"""

    def __init__(self):
        """Initialize database service"""
        pass

    def _get_session(self) -> Session:
        """Get a new database session"""
        return SessionLocal()

    def create_file_record(
        self,
        file_id: str,
        original_filename: str,
        file_path: str,
        file_size: Optional[int] = None,
        row_count: Optional[int] = None,
        column_count: Optional[int] = None,
        columns_json: Optional[str] = None,
        status: str = "uploaded",
        file_type: str = "csv",
    ) -> File:
        """
        Create a new file record in the database

        Args:
            file_id: Unique file ID
            original_filename: Original filename from user
            file_path: Path to file on disk
            file_size: File size in bytes
            row_count: Number of rows in CSV
            column_count: Number of columns
            columns_json: JSON string of column names
            status: File status (uploaded, cleaning, cleaned, error)
            file_type: File extension/type

        Returns:
            Created File object
        """
        db = self._get_session()
        try:
            file_record = File(
                id=file_id,
                original_filename=original_filename,
                file_path=file_path,
                file_size=file_size,
                row_count=row_count,
                column_count=column_count,
                columns_json=columns_json,
                status=status,
                file_type=file_type,
            )
            db.add(file_record)
            db.commit()
            db.refresh(file_record)
            return file_record
        finally:
            db.close()

    def get_file_by_id(self, file_id: str) -> Optional[File]:
        """
        Get file by ID

        Args:
            file_id: File ID to lookup

        Returns:
            File object or None if not found
        """
        db = self._get_session()
        try:
            return db.query(File).filter(File.id == file_id).first()
        finally:
            db.close()

    def update_file_status(self, file_id: str, status: str) -> Optional[File]:
        """
        Update file status

        Args:
            file_id: File ID to update
            status: New status

        Returns:
            Updated File object or None if not found
        """
        db = self._get_session()
        try:
            file_record = db.query(File).filter(File.id == file_id).first()
            if file_record:
                file_record.status = status
                file_record.updated_at = datetime.utcnow()
                db.commit()
                db.refresh(file_record)
            return file_record
        finally:
            db.close()

    def update_file_metadata(
        self,
        file_id: str,
        row_count: Optional[int] = None,
        column_count: Optional[int] = None,
        columns_json: Optional[str] = None,
    ) -> Optional[File]:
        """
        Update file metadata

        Args:
            file_id: File ID to update
            row_count: Number of rows
            column_count: Number of columns
            columns_json: JSON string of column names

        Returns:
            Updated File object or None if not found
        """
        db = self._get_session()
        try:
            file_record = db.query(File).filter(File.id == file_id).first()
            if file_record:
                if row_count is not None:
                    file_record.row_count = row_count
                if column_count is not None:
                    file_record.column_count = column_count
                if columns_json is not None:
                    file_record.columns_json = columns_json
                file_record.updated_at = datetime.utcnow()
                db.commit()
                db.refresh(file_record)
            return file_record
        finally:
            db.close()

    def create_file_relationship(
        self, parent_file_id: str, child_file_id: str, relationship_type: str
    ) -> FileRelationship:
        """
        Create a relationship between two files

        Args:
            parent_file_id: Parent file ID (original)
            child_file_id: Child file ID (cleaned/report)
            relationship_type: Type of relationship ('cleaned' or 'report')

        Returns:
            Created FileRelationship object
        """
        db = self._get_session()
        try:
            relationship = FileRelationship(
                parent_file_id=parent_file_id,
                child_file_id=child_file_id,
                relationship_type=relationship_type,
            )
            db.add(relationship)
            db.commit()
            db.refresh(relationship)
            return relationship
        finally:
            db.close()

    def get_file_with_relationships(self, file_id: str) -> Dict:
        """
        Get file with all its relationships

        Args:
            file_id: File ID to lookup

        Returns:
            Dictionary with file info and related files
        """
        db = self._get_session()
        try:
            file_record = (
                db.query(File)
                .options(
                    joinedload(File.parent_relationships),
                    joinedload(File.child_relationships),
                )
                .filter(File.id == file_id)
                .first()
            )

            if not file_record:
                return {}

            result = {
                "id": file_record.id,
                "original_filename": file_record.original_filename,
                "file_path": file_record.file_path,
                "status": file_record.status,
                "created_at": file_record.created_at,
                "row_count": file_record.row_count,
                "column_count": file_record.column_count,
                "columns": (
                    json.loads(file_record.columns_json)
                    if file_record.columns_json
                    else []
                ),
            }

            # Get child relationships (cleaned files, reports)
            for rel in file_record.parent_relationships:
                child_file = db.query(File).filter(File.id == rel.child_file_id).first()
                if child_file:
                    if rel.relationship_type == "cleaned":
                        result["cleaned"] = {
                            "id": child_file.id,
                            "original_filename": child_file.original_filename,
                            "file_path": child_file.file_path,
                            "created_at": child_file.created_at,
                            "row_count": child_file.row_count,
                        }
                    elif rel.relationship_type == "report":
                        result["report"] = {
                            "id": child_file.id,
                            "original_filename": child_file.original_filename,
                            "file_path": child_file.file_path,
                            "created_at": child_file.created_at,
                        }

            # Get parent relationships (if this is a cleaned file)
            for rel in file_record.child_relationships:
                parent_file = (
                    db.query(File).filter(File.id == rel.parent_file_id).first()
                )
                if parent_file:
                    result["parent"] = {
                        "id": parent_file.id,
                        "original_filename": parent_file.original_filename,
                        "file_path": parent_file.file_path,
                        "created_at": parent_file.created_at,
                    }

            return result
        finally:
            db.close()

    def list_files(self, limit: int = 100, status: Optional[str] = None) -> List[File]:
        """
        List files with optional filtering

        Args:
            limit: Maximum number of files to return
            status: Optional status filter

        Returns:
            List of File objects
        """
        db = self._get_session()
        try:
            query = db.query(File).order_by(File.created_at.desc())

            if status:
                query = query.filter(File.status == status)

            return query.limit(limit).all()
        finally:
            db.close()

    def get_most_recent_file(self, status: Optional[str] = None) -> Optional[File]:
        """
        Get the most recent file

        Args:
            status: Optional status filter

        Returns:
            Most recent File object or None
        """
        db = self._get_session()
        try:
            query = db.query(File).order_by(File.created_at.desc())

            if status:
                query = query.filter(File.status == status)

            return query.first()
        finally:
            db.close()

    def delete_file_record(self, file_id: str) -> bool:
        """
        Delete file record from database (cascades to relationships)

        Args:
            file_id: File ID to delete

        Returns:
            True if deleted, False if not found
        """
        db = self._get_session()
        try:
            file_record = db.query(File).filter(File.id == file_id).first()
            if file_record:
                db.delete(file_record)
                db.commit()
                return True
            return False
        finally:
            db.close()

    def search_files(self, filename_query: str, limit: int = 50) -> List[File]:
        """
        Search files by filename

        Args:
            filename_query: Search query for filename
            limit: Maximum number of results

        Returns:
            List of matching File objects
        """
        db = self._get_session()
        try:
            return (
                db.query(File)
                .filter(File.original_filename.contains(filename_query))
                .order_by(File.created_at.desc())
                .limit(limit)
                .all()
            )
        finally:
            db.close()

    def create_metadata(
        self, file_id: str, metadata_key: str, metadata_value: str
    ) -> FileMetadata:
        """
        Create metadata entry for a file

        Args:
            file_id: File ID
            metadata_key: Metadata key
            metadata_value: Metadata value

        Returns:
            Created FileMetadata object
        """
        db = self._get_session()
        try:
            metadata = FileMetadata(
                file_id=file_id, metadata_key=metadata_key, metadata_value=metadata_value
            )
            db.add(metadata)
            db.commit()
            db.refresh(metadata)
            return metadata
        finally:
            db.close()

    def get_file_metadata(self, file_id: str) -> List[FileMetadata]:
        """
        Get all metadata for a file

        Args:
            file_id: File ID

        Returns:
            List of FileMetadata objects
        """
        db = self._get_session()
        try:
            return (
                db.query(FileMetadata)
                .filter(FileMetadata.file_id == file_id)
                .all()
            )
        finally:
            db.close()
