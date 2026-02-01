# Query API Routes
"""
API endpoints for querying documents using hybrid retrieval.
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import logging
import time

from api.schemas.query_schemas import QueryRequest, QueryResponse, ChunkResult
from src.retrieval.retriever import HybridRetriever, SearchResult
from src.utils.database import get_db_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/query", tags=["query"])


# Singleton retriever instance
_retriever: Optional[HybridRetriever] = None


def get_retriever() -> HybridRetriever:
    """Get or create singleton retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever(alpha=0.5)
    return _retriever


@router.post("", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    retriever: HybridRetriever = Depends(get_retriever)
):
    """
    Query documents using hybrid retrieval (BM25 + Vector Similarity).
    
    **Parameters:**
    - `query`: Search query string
    - `top_k`: Number of results to return (1-50, default: 5)
    - `doc_id`: Optional - search within specific document
    - `alpha`: BM25 weight (0.0=vector only, 1.0=BM25 only, default: 0.5)
    - `chunk_type`: Optional - filter by chunk type
    - `section_reference`: Optional - filter by section
    - `jurisdiction`: Optional - filter by jurisdiction
    - `document_type`: Optional - filter by document type
    
    **Returns:**
    - List of relevant chunks with hybrid scores
    - Breakdown of BM25 and vector scores
    - Retrieval time in milliseconds
    """
    try:
        start_time = time.time()
        
        # Update retriever alpha if different
        if retriever.alpha != request.alpha:
            retriever.alpha = request.alpha
        
        # Build filters
        filters = {}
        if request.chunk_type:
            filters['chunk_type'] = request.chunk_type
        if request.section_reference:
            filters['section_reference'] = request.section_reference
        
        # Perform hybrid search
        results = await retriever.search(
            query=request.query,
            top_k=request.top_k,
            doc_id=request.doc_id,
            filters=filters if filters else None,
            return_details=True
        )
        
        # Convert to response format
        chunk_results = [
            ChunkResult(
                chunk_id=r.chunk_id,
                doc_id=r.doc_id,
                chunk_index=r.chunk_index,
                chunk_text=r.chunk_text,
                chunk_type=r.chunk_type,
                section_reference=r.section_reference,
                section_title=r.section_title,
                score=round(r.score, 4),
                bm25_score=round(r.bm25_score, 4) if r.bm25_score is not None else None,
                vector_score=round(r.vector_score, 4) if r.vector_score is not None else None,
                metadata=r.metadata
            )
            for r in results
        ]
        
        retrieval_time_ms = (time.time() - start_time) * 1000
        
        return QueryResponse(
            query=request.query,
            total_results=len(chunk_results),
            results=chunk_results,
            retrieval_time_ms=round(retrieval_time_ms, 2),
            parameters={
                "top_k": request.top_k,
                "alpha": request.alpha,
                "doc_id": request.doc_id,
                "filters": filters if filters else None
            }
        )
        
    except Exception as e:
        logger.exception(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.post("/initialize", status_code=200)
async def initialize_retriever(
    doc_id: Optional[str] = None,
    retriever: HybridRetriever = Depends(get_retriever)
):
    """
    Initialize BM25 index for retrieval.
    
    Call this endpoint once after uploading documents to build the BM25 index.
    The index is built from all chunks in the database (or filtered by doc_id).
    
    **Parameters:**
    - `doc_id`: Optional - initialize index for specific document only
    
    **Returns:**
    - Status message
    """
    try:
        await retriever.initialize_bm25(doc_id)
        return {
            "status": "success",
            "message": f"BM25 index initialized{' for document: ' + doc_id if doc_id else ''}",
            "doc_id": doc_id
        }
    except Exception as e:
        logger.exception(f"Initialization failed: {e}")
        raise HTTPException(status_code=500, detail=f"Initialization failed: {str(e)}")
