# Query API Schemas
"""
Pydantic schemas for query requests and responses.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime


class QueryRequest(BaseModel):
    """Request schema for querying documents."""
    
    query: str = Field(..., min_length=1, max_length=1000, description="Search query")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of results to return")
    doc_id: Optional[str] = Field(None, description="Search within specific document")
    alpha: float = Field(default=0.5, ge=0.0, le=1.0, description="BM25 weight (0=vector only, 1=BM25 only)")
    
    # Filters
    chunk_type: Optional[str] = Field(None, description="Filter by chunk type (clause, section, etc.)")
    section_reference: Optional[str] = Field(None, description="Filter by section (e.g., '1.', '2.3')")
    jurisdiction: Optional[str] = Field(None, description="Filter by jurisdiction (e.g., 'US-CA')")
    document_type: Optional[str] = Field(None, description="Filter by document type")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the confidentiality requirements?",
                "top_k": 5,
                "alpha": 0.5
            }
        }


class ChunkResult(BaseModel):
    """Individual chunk result."""
    
    chunk_id: int
    doc_id: str
    chunk_index: int
    chunk_text: str
    chunk_type: str
    section_reference: Optional[str]
    section_title: Optional[str]
    score: float = Field(..., description="Hybrid score (0-1)")
    bm25_score: Optional[float] = Field(None, description="BM25 component score")
    vector_score: Optional[float] = Field(None, description="Vector similarity component score")
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class QueryResponse(BaseModel):
    """Response schema for query results."""
    
    query: str
    total_results: int
    results: List[ChunkResult]
    retrieval_time_ms: float
    parameters: Dict[str, Any] = Field(description="Query parameters used")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the confidentiality requirements?",
                "total_results": 3,
                "results": [
                    {
                        "chunk_id": 42,
                        "doc_id": "US-CA_employment_contract_20260128_abc123",
                        "chunk_index": 5,
                        "chunk_text": "4.1 Confidential Information. Employee acknowledges...",
                        "chunk_type": "clause",
                        "section_reference": "4.1",
                        "section_title": "Confidential Information",
                        "score": 0.92,
                        "bm25_score": 0.85,
                        "vector_score": 0.98
                    }
                ],
                "retrieval_time_ms": 45.2,
                "parameters": {"top_k": 5, "alpha": 0.5}
            }
        }
