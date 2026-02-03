"""
Secured answer generation endpoints with authentication and monitoring.
"""

import logging
import time
from fastapi import APIRouter, HTTPException, status, Request, Depends
from starlette.responses import Response
from typing import Optional

from api.schemas.answer_schemas import AnswerRequest, AnswerResponse, CitationSchema
from api.middleware.auth import get_current_user, get_optional_user, AuthUser
from api.middleware.rate_limiter_v2 import rate_limiter
from api.middleware.validation import validator
from api.middleware.cost_tracker import cost_tracker
from api.middleware.logging_config import request_logger
from src.generation.answer_generator import AnswerGenerator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/answer", tags=["Answer Generation - Secured"])

# Singleton answer generator
_answer_generator: Optional[AnswerGenerator] = None


def get_answer_generator() -> AnswerGenerator:
    """Get or create answer generator singleton."""
    global _answer_generator
    if _answer_generator is None:
        _answer_generator = AnswerGenerator(
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            temperature=0.3,
            enable_cache=True
        )
    return _answer_generator


@router.post(
    "/initialize",
    status_code=status.HTTP_200_OK,
    summary="Initialize answer generation system (Admin only)"
)
async def initialize_answer_system(
    request: Request,
    user: AuthUser = Depends(get_current_user)
):
    # Rate limit: 5 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=5)
    """
    Initialize the answer generation system (requires authentication).
    
    Initializes BM25 retrieval index. Call after documents are uploaded.
    """
    try:
        generator = get_answer_generator()
        await generator.initialize_retrieval()
        
        request_logger.log_security_event(
            event_type="system_initialization",
            user_id=user.user_id,
            details="Answer system initialized",
            severity="info"
        )
        
        return {
            "status": "success",
            "message": "Answer generation system initialized",
            "model": generator.llm_client.model_name,
            "provider": generator.llm_client.provider
        }
    
    except Exception as e:
        logger.error(f"Answer system initialization failed: {e}", exc_info=True)
        request_logger.log_error(
            error_type="InitializationError",
            error_message=str(e),
            endpoint="/answer/initialize",
            user_id=user.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Initialization failed: {str(e)}"
        )


@router.post(
    "",
    response_model=AnswerResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate answer for question (Authenticated)",
    description="RAG-based answer generation with full security and cost tracking"
)
async def generate_answer(
    request: Request,
    answer_request: AnswerRequest,
    user: AuthUser = Depends(get_current_user)
):
    # Rate limit: 10 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=10)
    """
    Generate answer for a legal question using RAG (requires authentication).
    
    Security features:
    - API key or JWT authentication required
    - Rate limiting (10 requests/minute per user)
    - Input validation and sanitization
    - Cost tracking and quota enforcement
    - Structured logging
    
    This endpoint:
    1. Validates and sanitizes input
    2. Checks user quota
    3. Retrieves relevant document chunks
    4. Generates answer using LLM
    5. Tracks cost and usage
    6. Returns answer with citations
    """
    start_time = time.time()
    
    try:
        # 1. Input validation
        question = validator.validate_question(answer_request.question)
        
        # 2. Get answer generator
        generator = get_answer_generator()
        model_name = generator.llm_client.model_name
        
        # 3. Check quota before processing
        cost_tracker.check_quota(user.user_id, model_name, estimated_tokens=1000)
        
        # 4. Generate answer
        answer = await generator.generate_answer(
            question=question,
            filters=answer_request.filters
        )
        
        # 5. Record usage and cost
        if answer.prompt_tokens and answer.completion_tokens:
            cost_tracker.record_usage(
                user_id=user.user_id,
                model=model_name,
                prompt_tokens=answer.prompt_tokens,
                completion_tokens=answer.completion_tokens
            )
        
        # 6. Log successful request
        duration_ms = (time.time() - start_time) * 1000
        request_logger.log_request(
            endpoint="/answer",
            method="POST",
            user_id=user.user_id,
            duration_ms=duration_ms,
            status_code=200,
            confidence=answer.confidence,
            model=model_name,
            tokens=answer.prompt_tokens + (answer.completion_tokens or 0) if answer.prompt_tokens else None
        )
        
        # 7. Convert to response schema
        return AnswerResponse(
            question=answer.question,
            answer=answer.answer,
            answer_html=answer.answer_html,
            citations=[
                CitationSchema(
                    citation_number=c.citation_number,
                    chunk_id=c.chunk_id,
                    source_doc=c.source_doc,
                    section=c.section,
                    text=c.text,
                    score=c.score
                ) for c in answer.citations
            ],
            confidence=answer.confidence,
            model=answer.model,
            provider=answer.provider,
            retrieval_time_ms=answer.retrieval_time_ms,
            generation_time_ms=answer.generation_time_ms,
            total_chunks_retrieved=answer.total_chunks_retrieved,
            metadata=answer.metadata
        )
    
    except HTTPException:
        raise  # Re-raise HTTP exceptions (validation, quota, etc.)
    
    except Exception as e:
        logger.error(f"Answer generation failed: {e}", exc_info=True)
        request_logger.log_error(
            error_type=type(e).__name__,
            error_message=str(e),
            endpoint="/answer",
            user_id=user.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Answer generation failed: {str(e)}"
        )


@router.get(
    "/usage",
    summary="Get usage statistics (Authenticated)",
    description="View your API usage and remaining quota"
)
async def get_usage_stats(
    request: Request,
    user: AuthUser = Depends(get_current_user)
):
    # Rate limit: 30 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=30)
    
    """
    Get usage statistics for the authenticated user.
    
    Returns quota information, requests made, and costs.
    """
    return cost_tracker.get_user_stats(user.user_id)


@router.get(
    "/global-stats",
    summary="Get global usage statistics (Admin only)",
    description="View system-wide usage and costs (requires admin)"
)
async def get_global_stats(
    request: Request,
    user: AuthUser = Depends(get_current_user)
):
    # Rate limit: 10 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=10)
    
    """
    Get global usage statistics (admin only).
    
    Returns system-wide token usage and costs.
    """
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    
    return cost_tracker.get_global_stats()
