"""
Answer generation API endpoints.
RAG-based question answering with Gemini.
"""

import logging
from fastapi import APIRouter, HTTPException, status
from typing import Optional

from api.schemas.answer_schemas import AnswerRequest, AnswerResponse, CitationSchema
from src.generation.answer_generator import AnswerGenerator
from src.utils.audit.audit_logger import log_api_request

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/answer", tags=["Answer Generation"])

# Singleton answer generator
_answer_generator: Optional[AnswerGenerator] = None


def get_answer_generator() -> AnswerGenerator:
    """Get or create answer generator singleton."""
    global _answer_generator
    if _answer_generator is None:
        _answer_generator = AnswerGenerator(
            llm_provider="gemini",  # Use Gemini by default
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            temperature=0.3
        )
    return _answer_generator


@router.post(
    "/initialize",
    status_code=status.HTTP_200_OK,
    summary="Initialize answer generation system",
    description="Initialize BM25 index for retrieval. Call this before using /answer endpoint."
)
async def initialize_answer_system():
    """
    Initialize the answer generation system.
    
    This endpoint initializes the BM25 retrieval index which is required
    for question answering. Should be called once after documents are uploaded.
    
    Returns:
        Success message with initialization status
    """
    try:
        generator = get_answer_generator()
        await generator.initialize_retrieval()
        
        return {
            "status": "success",
            "message": "Answer generation system initialized",
            "model": generator.llm_client.model_name,
            "provider": "gemini"
        }
    
    except Exception as e:
        logger.error(f"Answer system initialization failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Initialization failed: {str(e)}"
        )


@router.post(
    "",
    response_model=AnswerResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate answer for question",
    description="Use RAG to generate grounded answers from legal documents with Gemini."
)
@log_api_request(endpoint="/answer")
async def generate_answer(request: AnswerRequest):
    """
    Generate answer for a legal question using RAG.
    
    This endpoint:
    1. Retrieves relevant document chunks using hybrid search
    2. Constructs a prompt with retrieved context
    3. Generates an answer using Gemini
    4. Returns answer with source citations
    
    The answer is grounded in the retrieved documents and includes
    citations for transparency and verification.
    
    Args:
        request: AnswerRequest with question and optional filters
        
    Returns:
        AnswerResponse with generated answer and citations
    """
    try:
        generator = get_answer_generator()
        
        # Override provider if specified
        if request.provider:
            from src.generation.llm_client import get_llm_client
            generator.llm_client = get_llm_client(provider=request.provider)
        
        # Override parameters
        generator.retrieval_top_k = request.top_k
        generator.temperature = request.temperature
        
        # Generate answer
        answer = await generator.generate_answer(
            question=request.question,
            filters=request.filters
        )
        
        # Convert to response schema
        return AnswerResponse(
            question=answer.question,
            answer=answer.answer,
            answer_html=answer.answer_html,
            citations=[
                CitationSchema(
                    citation_number=cit.citation_number,
                    chunk_id=cit.chunk_id,
                    source_doc=cit.source_doc,
                    section=cit.section,
                    text=cit.text,
                    score=cit.score,
                    document_url=f"/documents/{cit.source_doc}"
                )
                for cit in answer.citations
            ],
            confidence=answer.confidence,
            model=answer.model,
            provider=answer.provider,
            retrieval_time_ms=answer.retrieval_time_ms,
            generation_time_ms=answer.generation_time_ms,
            total_chunks_retrieved=answer.total_chunks_retrieved,
            prompt_tokens=answer.prompt_tokens,
            completion_tokens=answer.completion_tokens
        )
    
    except Exception as e:
        logger.error(f"Answer generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Answer generation failed: {str(e)}"
        )


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Check answer system health",
    description="Validate LLM API connection and retrieval system status."
)
async def health_check():
    """
    Check health of answer generation system.
    
    Returns:
        Status of LLM client and retrieval system
    """
    try:
        generator = get_answer_generator()
        
        # Validate LLM connection
        llm_healthy = generator.llm_client.validate_connection()
        
        # Check if retrieval is initialized
        retrieval_initialized = generator.retriever._bm25_initialized
        
        return {
            "status": "healthy" if llm_healthy else "degraded",
            "llm_client": {
                "provider": "gemini",
                "model": generator.llm_client.model_name,
                "connected": llm_healthy
            },
            "retrieval": {
                "initialized": retrieval_initialized
            }
        }
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
