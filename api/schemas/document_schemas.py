"""
Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


class DocumentMetadata(BaseModel):
    """Metadata for document upload."""
    
    jurisdiction: Optional[str] = Field(
        None,
        description="Legal jurisdiction (e.g., 'US-CA', 'UK', 'EU')",
        examples=["US-CA", "US-NY", "UK"]
    )
    document_type: Optional[str] = Field(
        None,
        description="Type of document (e.g., 'contract', 'policy', 'regulation')",
        examples=["employment_contract", "privacy_policy", "regulation"]
    )
    effective_date: Optional[str] = Field(
        None,
        description="Date the document becomes effective (ISO format: YYYY-MM-DD)",
        examples=["2024-01-01"]
    )
    expiration_date: Optional[str] = Field(
        None,
        description="Date the document expires (ISO format: YYYY-MM-DD)",
        examples=["2025-12-31"]
    )
    version: Optional[str] = Field(
        None,
        description="Document version number",
        examples=["1.0", "2.3"]
    )
    tenant_id: Optional[str] = Field(
        None,
        description="Tenant identifier for multi-tenant deployments"
    )
    uploaded_by: Optional[str] = Field(
        None,
        description="User ID of uploader"
    )
    access_level: Optional[str] = Field(
        default="private",
        description="Access level: private, team, or public"
    )
    
    @field_validator('access_level')
    @classmethod
    def validate_access_level(cls, v):
        """Validate access level is one of the allowed values."""
        allowed = ['private', 'team', 'public']
        if v and v not in allowed:
            raise ValueError(f"access_level must be one of: {', '.join(allowed)}")
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "jurisdiction": "US-CA",
                "document_type": "employment_contract",
                "effective_date": "2024-01-01",
                "version": "1.0",
                "access_level": "private"
            }
        }


class DocumentUploadResponse(BaseModel):
    """Response from document upload."""
    
    success: bool = Field(description="Whether upload was successful")
    doc_id: Optional[str] = Field(None, description="Generated document ID")
    message: str = Field(description="Status message")
    filename: Optional[str] = Field(None, description="Original filename")
    file_size: Optional[int] = Field(None, description="File size in bytes")
    status: Optional[str] = Field(None, description="Processing status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "doc_id": "US-CA_contract_20260128_a1b2c3d4",
                "message": "Document uploaded successfully",
                "filename": "employment_contract.pdf",
                "file_size": 1048576,
                "status": "uploaded"
            }
        }


class DocumentStatusResponse(BaseModel):
    """Response with document processing status."""
    
    doc_id: str = Field(description="Document ID")
    filename: str = Field(description="Original filename")
    status: str = Field(description="Processing status: uploaded, processing, completed, failed")
    chunks_created: int = Field(default=0, description="Number of chunks created")
    processing_started_at: Optional[datetime] = Field(None, description="When processing started")
    processing_completed_at: Optional[datetime] = Field(None, description="When processing completed")
    processing_error: Optional[str] = Field(None, description="Error message if processing failed")
    created_at: datetime = Field(description="When document was uploaded")
    
    class Config:
        json_schema_extra = {
            "example": {
                "doc_id": "US-CA_contract_20260128_a1b2c3d4",
                "filename": "employment_contract.pdf",
                "status": "completed",
                "chunks_created": 47,
                "processing_started_at": "2026-01-28T16:30:00",
                "processing_completed_at": "2026-01-28T16:30:15",
                "processing_error": None,
                "created_at": "2026-01-28T16:29:45"
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response."""
    
    success: bool = Field(default=False, description="Always false for errors")
    error: str = Field(description="Error message")
    details: Optional[str] = Field(None, description="Additional error details")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "error": "File validation failed",
                "details": "Unsupported file type: .exe. Allowed: .pdf, .docx, .txt"
            }
        }


class HealthCheckResponse(BaseModel):
    """Health check response."""
    
    status: str = Field(description="Service status")
    version: str = Field(description="API version")
    database: str = Field(description="Database connection status")
    timestamp: datetime = Field(description="Current server time")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "0.1.0",
                "database": "connected",
                "timestamp": "2026-01-28T16:30:00"
            }
        }
