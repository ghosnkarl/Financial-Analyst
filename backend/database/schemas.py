"""
Pydantic schemas for request/response validation
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class FileBase(BaseModel):
    """Base file schema"""

    original_filename: str
    file_type: str = "csv"
    file_path: str
    file_size: Optional[int] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    columns_json: Optional[str] = None
    status: str = "uploaded"


class FileCreate(FileBase):
    """Schema for creating a file record"""

    id: str = Field(..., min_length=1, max_length=12)


class FileUpdate(BaseModel):
    """Schema for updating a file record"""

    status: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    columns_json: Optional[str] = None


class FileResponse(FileBase):
    """Schema for file response"""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FileRelationshipBase(BaseModel):
    """Base file relationship schema"""

    parent_file_id: str
    child_file_id: str
    relationship_type: str


class FileRelationshipCreate(FileRelationshipBase):
    """Schema for creating a relationship"""

    pass


class FileRelationshipResponse(FileRelationshipBase):
    """Schema for relationship response"""

    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class FileWithRelationships(FileResponse):
    """File with its relationships"""

    cleaned_file: Optional[FileResponse] = None
    report_file: Optional[FileResponse] = None
    parent_file: Optional[FileResponse] = None


class FileMetadataBase(BaseModel):
    """Base metadata schema"""

    metadata_key: str
    metadata_value: Optional[str] = None


class FileMetadataCreate(FileMetadataBase):
    """Schema for creating metadata"""

    file_id: str


class FileMetadataResponse(FileMetadataBase):
    """Schema for metadata response"""

    id: int
    file_id: str
    created_at: datetime

    class Config:
        from_attributes = True
