"""
SQLAlchemy models for file management
"""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class File(Base):
    """File metadata model"""

    __tablename__ = "files"

    id = Column(String(12), primary_key=True)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(10), default="csv")
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer)
    row_count = Column(Integer)
    column_count = Column(Integer)
    columns_json = Column(Text)
    status = Column(String(20), default="uploaded")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    parent_relationships = relationship(
        "FileRelationship",
        foreign_keys="FileRelationship.parent_file_id",
        back_populates="parent_file",
        cascade="all, delete-orphan",
    )
    child_relationships = relationship(
        "FileRelationship",
        foreign_keys="FileRelationship.child_file_id",
        back_populates="child_file",
        cascade="all, delete-orphan",
    )
    metadata_entries = relationship(
        "FileMetadata", back_populates="file", cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (
        Index("idx_files_created_at", "created_at"),
        Index("idx_files_status", "status"),
    )

    def __repr__(self):
        return f"<File(id={self.id}, filename={self.original_filename}, status={self.status})>"


class FileRelationship(Base):
    """File relationship model for tracking original -> cleaned -> report chains"""

    __tablename__ = "file_relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    parent_file_id = Column(
        String(12), ForeignKey("files.id", ondelete="CASCADE"), nullable=False
    )
    child_file_id = Column(
        String(12), ForeignKey("files.id", ondelete="CASCADE"), nullable=False
    )
    relationship_type = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    parent_file = relationship(
        "File", foreign_keys=[parent_file_id], back_populates="parent_relationships"
    )
    child_file = relationship(
        "File", foreign_keys=[child_file_id], back_populates="child_relationships"
    )

    # Indexes
    __table_args__ = (
        Index("idx_file_relationships_parent", "parent_file_id"),
        Index("idx_file_relationships_child", "child_file_id"),
    )

    def __repr__(self):
        return f"<FileRelationship(parent={self.parent_file_id}, child={self.child_file_id}, type={self.relationship_type})>"


class FileMetadata(Base):
    """Optional metadata for extensibility"""

    __tablename__ = "file_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(
        String(12), ForeignKey("files.id", ondelete="CASCADE"), nullable=False
    )
    metadata_key = Column(String(100), nullable=False)
    metadata_value = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    file = relationship("File", back_populates="metadata_entries")

    # Indexes
    __table_args__ = (
        Index("idx_file_metadata_file_id", "file_id"),
        Index("idx_file_metadata_key", "metadata_key"),
    )

    def __repr__(self):
        return f"<FileMetadata(file_id={self.file_id}, key={self.metadata_key})>"
