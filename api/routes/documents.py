"""
Document management API routes.
Handles document upload, status checking, and management.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from typing import Optional
import logging
import json

from api.schemas.document_schemas import (
    DocumentMetadata,
    DocumentUploadResponse,
    DocumentStatusResponse,
    ErrorResponse
)
from src.ingestion.ingestion import DocumentIngestion
from src.utils.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

# Initialize document ingestion
ingestion = DocumentIngestion(storage_path="data/raw")


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
    description="""
    Upload a legal document for processing.
    
    Supported formats: PDF, DOCX, TXT
    Maximum file size: 50MB
    
    The document will be validated, stored, and queued for processing.
    Processing includes:
    1. Text extraction
    2. Structural analysis
    3. Semantic chunking
    4. Embedding generation
    5. Indexing for retrieval
    """
)
async def upload_document(
    file: UploadFile = File(..., description="Document file to upload"),
    metadata: Optional[str] = Form(
        None,
        description="JSON string of document metadata (jurisdiction, document_type, etc.)"
    )
):
    """Upload and process a document."""
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Parse metadata
        metadata_dict = {}
        if metadata:
            try:
                metadata_dict = json.loads(metadata)
                # Validate metadata using Pydantic
                DocumentMetadata(**metadata_dict)
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid JSON in metadata field"
                )
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid metadata: {str(e)}"
                )
        
        # Ingest document
        logger.info(f"Uploading document: {file.filename} ({len(file_content)} bytes)")
        success, error, doc_id = await ingestion.ingest_document(
            filename=file.filename,
            file_content=file_content,
            metadata=metadata_dict
        )
        
        if not success:
            logger.error(f"Upload failed: {error}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error
            )
        
        logger.info(f"Document uploaded successfully: {doc_id}")
        
        return DocumentUploadResponse(
            success=True,
            doc_id=doc_id,
            message="Document uploaded successfully. Processing will begin shortly.",
            filename=file.filename,
            file_size=len(file_content),
            status="uploaded"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error during upload: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.get(
    "/{doc_id}/status",
    response_model=DocumentStatusResponse,
    summary="Get document status",
    description="Check the processing status of an uploaded document."
)
async def get_document_status(doc_id: str):
    """Get processing status for a document."""
    
    try:
        logger.info(f"Checking status for document: {doc_id}")
        
        status_info = await ingestion.get_document_status(doc_id)
        
        if not status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {doc_id}"
            )
        
        return DocumentStatusResponse(**status_info)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error retrieving document status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.get(
    "/{doc_id}",
    summary="Get document information",
    description="Retrieve detailed information about a document."
)
async def get_document(doc_id: str):
    """Get detailed document information."""
    
    try:
        status_info = await ingestion.get_document_status(doc_id)
        
        if not status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {doc_id}"
            )
        
        return status_info
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error retrieving document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )
