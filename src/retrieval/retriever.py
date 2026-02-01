# Hybrid Retrieval Module
"""
Combine BM25 lexical search with vector semantic search for optimal retrieval.
Supports filtering by jurisdiction, document type, and date ranges.
"""

from typing import List, Dict, Optional, Tuple
import logging
import numpy as np
from dataclasses import dataclass
from datetime import datetime

from rank_bm25 import BM25Okapi
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.models import DocumentChunk, Document
from src.utils.database import get_db_session
from src.generation.embedder import get_embedding_generator
from src.retrieval.reranker import Reranker, convert_to_chunk_dict

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Represents a single search result."""
    chunk_id: str
    source_doc: str
    text: str
    section: Optional[str]
    section_title: Optional[str]
    clause_type: Optional[str]
    score: float
    bm25_score: Optional[float] = None
    vector_score: Optional[float] = None
    vector_score: Optional[float] = None
    metadata: Optional[Dict] = None


class BM25Retriever:
    """
    Lexical search using BM25 algorithm.
    Best for keyword matching and exact phrase retrieval.
    """
    
    def __init__(self):
        self.corpus = []
        self.chunk_ids = []
        self.bm25 = None
        self._initialized = False
    
    async def initialize(self, source_doc: Optional[str] = None):
        """
        Initialize BM25 index from database chunks.
        
        Args:
            source_doc: Optional - index only chunks from specific document
        """
        logger.info("Initializing BM25 retriever...")
        
        async with get_db_session() as session:
            # Build query
            query = select(DocumentChunk)
            
            if source_doc:
                query = query.where(DocumentChunk.source_doc == source_doc)
            
            result = await session.execute(query)
            chunks = result.scalars().all()
        
        if not chunks:
            logger.warning("No chunks found in database")
            return
        
        # Build corpus
        self.corpus = []
        self.chunk_ids = []
        
        for chunk in chunks:
            # Tokenize text (simple whitespace + lowercase)
            tokens = chunk.text.lower().split()
            self.corpus.append(tokens)
            self.chunk_ids.append(chunk.chunk_id)
        
        # Create BM25 index
        self.bm25 = BM25Okapi(self.corpus)
        self._initialized = True
        
        logger.info(f"BM25 index initialized with {len(self.corpus)} chunks")
    
    def search(self, query: str, top_k: int = 10) -> List[Tuple[int, float]]:
        """
        Search using BM25.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of (chunk_id, score) tuples
        """
        if not self._initialized:
            logger.error("BM25 retriever not initialized. Call initialize() first.")
            return []
        
        # Tokenize query
        query_tokens = query.lower().split()
        
        # Get BM25 scores
        scores = self.bm25.get_scores(query_tokens)
        
        # Get top-k indices
        top_indices = np.argsort(scores)[::-1][:top_k]
        
        # Return chunk IDs and scores
        results = [
            (self.chunk_ids[idx], float(scores[idx]))
            for idx in top_indices
            if scores[idx] > 0  # Filter out zero scores
        ]
        
        return results


class VectorRetriever:
    """
    Semantic search using vector embeddings and cosine similarity.
    Best for conceptual matching and understanding query intent.
    """
    
    def __init__(self):
        self.embedder = get_embedding_generator()
    
    async def search(
        self,
        query: str,
        top_k: int = 10,
        source_doc: Optional[str] = None,
        filters: Optional[Dict] = None
    ) -> List[Tuple[str, float]]:
        """
        Search using vector similarity.
        
        Args:
            query: Search query
            top_k: Number of results to return
            source_doc: Optional - search only in specific document
            filters: Optional metadata filters
            
        Returns:
            List of (chunk_id, score) tuples
        """
        # Generate query embedding
        query_embedding = self.embedder.generate_embedding(query)
        query_list = query_embedding.tolist()
        
        async with get_db_session() as session:
            # Build query with cosine distance
            query_stmt = select(
                DocumentChunk.chunk_id,
                DocumentChunk.embedding.cosine_distance(query_list).label('distance')
            ).where(
                DocumentChunk.embedding.isnot(None)
            )
            
            # Add source_doc filter
            if source_doc:
                query_stmt = query_stmt.where(DocumentChunk.source_doc == source_doc)
            
            # Add metadata filters
            if filters:
                if 'clause_type' in filters:
                    query_stmt = query_stmt.where(
                        DocumentChunk.clause_type == filters['clause_type']
                    )
                if 'section' in filters:
                    query_stmt = query_stmt.where(
                        DocumentChunk.section.like(f"{filters['section']}%")
                    )
            
            # Order by similarity (lower distance = higher similarity)
            query_stmt = query_stmt.order_by('distance').limit(top_k)
            
            result = await session.execute(query_stmt)
            rows = result.all()
        
        # Convert distance to similarity score (1 - distance)
        # For cosine distance: similarity = 1 - distance
        results = [(row.chunk_id, 1.0 - float(row.distance)) for row in rows]
        
        return results


class HybridRetriever:
    """
    Combines BM25 and vector search for optimal retrieval.
    Uses weighted combination of scores with configurable alpha parameter.
    """
    
    def __init__(self, alpha: float = 0.5, enable_reranking: bool = False):
        """
        Initialize hybrid retriever.
        
        Args:
            alpha: Weight for BM25 score (1-alpha for vector score)
                   0.0 = pure vector search
                   1.0 = pure BM25 search
                   0.5 = equal weighting (default)
            enable_reranking: Whether to use cross-encoder reranking
        """
        self.alpha = alpha
        self.enable_reranking = enable_reranking
        self.bm25_retriever = BM25Retriever()
        self.vector_retriever = VectorRetriever()
        self._bm25_initialized = False
        
        # Initialize reranker if enabled
        self.reranker = None
        if enable_reranking:
            logger.info("Initializing cross-encoder reranker")
            self.reranker = Reranker()
    
    async def initialize_bm25(self, source_doc: Optional[str] = None):
        """Initialize BM25 index."""
        await self.bm25_retriever.initialize(source_doc)
        self._bm25_initialized = True
    
    async def search(
        self,
        query: str,
        top_k: int = 10,
        source_doc: Optional[str] = None,
        filters: Optional[Dict] = None,
        return_details: bool = True
    ) -> List[SearchResult]:
        """
        Hybrid search combining BM25 and vector similarity.
        
        Args:
            query: Search query
            top_k: Number of results to return
            source_doc: Optional - search only in specific document
            filters: Optional metadata filters
            return_details: Whether to fetch full chunk details
            
        Returns:
            List of SearchResult objects sorted by hybrid score
        """
        # Initialize BM25 if needed
        if not self._bm25_initialized:
            await self.initialize_bm25(source_doc)
        
        # Get BM25 results
        bm25_results = self.bm25_retriever.search(query, top_k=top_k * 2)
        
        # Get vector results
        vector_results = await self.vector_retriever.search(
            query, 
            top_k=top_k * 2, 
            source_doc=source_doc, 
            filters=filters
        )
        
        # Normalize scores
        bm25_scores = self._normalize_scores([score for _, score in bm25_results])
        vector_scores = self._normalize_scores([score for _, score in vector_results])
        
        # Create score dictionaries
        bm25_dict = {chunk_id: score for (chunk_id, _), score in zip(bm25_results, bm25_scores)}
        vector_dict = {chunk_id: score for (chunk_id, _), score in zip(vector_results, vector_scores)}
        
        # Combine scores
        all_chunk_ids = set(bm25_dict.keys()) | set(vector_dict.keys())
        
        hybrid_scores = {}
        for chunk_id in all_chunk_ids:
            bm25_score = bm25_dict.get(chunk_id, 0.0)
            vector_score = vector_dict.get(chunk_id, 0.0)
            
            # Weighted combination
            hybrid_score = self.alpha * bm25_score + (1 - self.alpha) * vector_score
            
            hybrid_scores[chunk_id] = {
                'hybrid': hybrid_score,
                'bm25': bm25_score,
                'vector': vector_score
            }
        
        # Sort by hybrid score
        sorted_chunk_ids = sorted(
            hybrid_scores.keys(),
            key=lambda x: hybrid_scores[x]['hybrid'],
            reverse=True
        )[:top_k * 2 if self.enable_reranking else top_k]  # Get more if reranking
        
        # Fetch full chunk details
        if return_details:
            results = await self._fetch_chunk_details(sorted_chunk_ids, hybrid_scores)
        else:
            results = [
                SearchResult(
                    chunk_id=chunk_id,
                    source_doc="",
                    text="",
                    section=None,
                    section_title=None,
                    clause_type=None,
                    score=hybrid_scores[chunk_id]['hybrid'],
                    bm25_score=hybrid_scores[chunk_id]['bm25'],
                    vector_score=hybrid_scores[chunk_id]['vector']
                )
                for chunk_id in sorted_chunk_ids
            ]
        
        # Apply reranking if enabled
        if self.enable_reranking and self.reranker and results:
            # Convert SearchResult to dict format for reranker
            chunks_for_rerank = [
                {
                    'chunk_id': r.chunk_id,
                    'text': r.text,
                    'source_doc': r.source_doc,
                    'section': r.section or '',
                    'score': r.score,
                    'metadata': r.metadata or {}
                }
                for r in results
            ]
            
            # Rerank
            reranked = self.reranker.rerank(query, chunks_for_rerank, top_k=top_k)
            
            # Convert back to SearchResult
            results = [
                SearchResult(
                    chunk_id=rr.chunk_id,
                    source_doc=rr.source_doc,
                    text=rr.text,
                    section=rr.section,
                    section_title=None,
                    clause_type=None,
                    score=rr.rerank_score,
                    bm25_score=None,
                    vector_score=None,
                    metadata={'original_score': rr.original_score}
                )
                for rr in reranked
            ]
        
        return results
    
    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """Normalize scores to [0, 1] range using min-max normalization."""
        if not scores:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return [(s - min_score) / (max_score - min_score) for s in scores]
    
    async def _fetch_chunk_details(
        self,
        chunk_ids: List[str],
        scores: Dict[str, Dict[str, float]]
    ) -> List[SearchResult]:
        """Fetch full chunk details from database."""
        if not chunk_ids:
            return []
        
        async with get_db_session() as session:
            result = await session.execute(
                select(DocumentChunk).where(DocumentChunk.chunk_id.in_(chunk_ids))
            )
            chunks = {chunk.chunk_id: chunk for chunk in result.scalars().all()}
        
        # Build results in order
        results = []
        for chunk_id in chunk_ids:
            chunk = chunks.get(chunk_id)
            if chunk:
                results.append(SearchResult(
                    chunk_id=chunk.chunk_id,
                    source_doc=chunk.source_doc,
                    text=chunk.text,
                    section=chunk.section,
                    section_title=chunk.section_title,
                    clause_type=chunk.clause_type,
                    score=scores[chunk_id]['hybrid'],
                    bm25_score=scores[chunk_id]['bm25'],
                    vector_score=scores[chunk_id]['vector']
                ))
        
        return results
 
