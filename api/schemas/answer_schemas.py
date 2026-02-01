"""
API schemas for answer generation endpoints.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class CitationSchema(BaseModel):
    """Citation/source for generated answer."""
    citation_number: int = Field(..., description="Citation number (1-indexed) for [Document N] references")
    chunk_id: str = Field(..., description="Unique chunk identifier")
    source_doc: str = Field(..., description="Source document ID")
    section: Optional[str] = Field(None, description="Document section reference")
    text: str = Field(..., description="Excerpt text (truncated)")
    score: float = Field(..., description="Relevance score", ge=0, le=1)
    document_url: Optional[str] = Field(None, description="URL to view full document (if available)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "citation_number": 1,
                "chunk_id": "doc123_chunk_5",
                "source_doc": "US-CA_employment_contract_20260128",
                "section": "3.1",
                "text": "Employee shall not disclose confidential information...",
                "score": 0.89,
                "document_url": "/documents/US-CA_employment_contract_20260128"
            }
        }


class AnswerRequest(BaseModel):
    """Request for question answering."""
    question: str = Field(..., description="Question to answer", min_length=3, max_length=1000)
    filters: Optional[Dict[str, str]] = Field(
        None,
        description="Optional metadata filters for retrieval (e.g., jurisdiction, document_type)"
    )
    top_k: int = Field(5, description="Number of chunks to retrieve", ge=1, le=20)
    temperature: float = Field(0.3, description="LLM temperature", ge=0, le=2)
    provider: Optional[str] = Field(None, description="LLM provider override (gemini/openai)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the confidentiality requirements for employees?",
                "filters": {"jurisdiction": "US-CA"},
                "top_k": 5,
                "temperature": 0.3
            }
        }


class AnswerResponse(BaseModel):
    """Response containing generated answer with sources."""
    question: str = Field(..., description="Original question")
    answer: str = Field(..., description="Generated answer with [Document N] references")
    answer_html: str = Field(..., description="HTML version with clickable citation links")
    citations: List[CitationSchema] = Field(..., description="Source citations ordered by appearance")
    confidence: float = Field(..., description="Answer confidence score", ge=0, le=1)
    model: str = Field(..., description="LLM model used")
    provider: str = Field(..., description="LLM provider used")
    retrieval_time_ms: float = Field(..., description="Time spent on retrieval (ms)")
    generation_time_ms: float = Field(..., description="Time spent on generation (ms)")
    total_chunks_retrieved: int = Field(..., description="Number of chunks retrieved")
    prompt_tokens: Optional[int] = Field(None, description="Tokens in prompt")
    completion_tokens: Optional[int] = Field(None, description="Tokens in completion")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the confidentiality requirements?",
                "answer": "According to the employment agreement [Document 1], employees must not disclose confidential information to third parties and must protect trade secrets.",
                "answer_html": "According to the employment agreement <a href=\"#citation-1\" class=\"citation-link\" data-chunk=\"doc123_chunk_2\">[Document 1]</a>, employees must not disclose confidential information to third parties and must protect trade secrets.",
                "citations": [
                    {
                        "citation_number": 1,
                        "chunk_id": "doc123_chunk_2",
                        "source_doc": "US-CA_employment_contract_20260128",
                        "section": "1.1",
                        "text": "Employee shall not disclose any Confidential Information...",
                        "score": 0.92,
                        "document_url": "/documents/US-CA_employment_contract_20260128"
                    }
                ],
                "confidence": 0.87,
                "model": "gemini-2.5-flash",
                "provider": "gemini",
                "retrieval_time_ms": 45.3,
                "generation_time_ms": 1234.5,
                "total_chunks_retrieved": 5,
                "prompt_tokens": 523,
                "completion_tokens": 87
            }
        }
