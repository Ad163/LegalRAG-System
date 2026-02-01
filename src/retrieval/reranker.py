"""
Cross-encoder re-ranking for improved retrieval relevance.
Uses a cross-encoder model to re-score retrieved chunks.
"""

import logging
from typing import List, Tuple
from sentence_transformers import CrossEncoder
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RerankResult:
    """Re-ranked chunk with updated score."""
    chunk_id: str
    text: str
    source_doc: str
    section: str
    original_score: float
    rerank_score: float
    metadata: dict


class Reranker:
    """Cross-encoder based re-ranker for retrieved chunks."""
    
    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        device: str = "cpu"
    ):
        """
        Initialize cross-encoder re-ranker.
        
        Args:
            model_name: Cross-encoder model name
            device: Device to run on (cpu/cuda)
        """
        self.model_name = model_name
        self.device = device
        
        logger.info(f"Loading cross-encoder: {model_name}")
        self.model = CrossEncoder(model_name, device=device)
        logger.info(f"Cross-encoder loaded on {device}")
    
    def rerank(
        self,
        query: str,
        chunks: List[dict],
        top_k: int = 5
    ) -> List[RerankResult]:
        """
        Re-rank chunks using cross-encoder.
        
        Args:
            query: Search query
            chunks: List of retrieved chunks with scores
            top_k: Number of top chunks to return
            
        Returns:
            List of re-ranked chunks with updated scores
        """
        if not chunks:
            return []
        
        # Prepare query-chunk pairs for cross-encoder
        pairs = [(query, chunk['text']) for chunk in chunks]
        
        # Get cross-encoder scores
        rerank_scores = self.model.predict(pairs)
        
        # Combine original chunks with new scores
        reranked = []
        for chunk, rerank_score in zip(chunks, rerank_scores):
            reranked.append(RerankResult(
                chunk_id=chunk['chunk_id'],
                text=chunk['text'],
                source_doc=chunk['source_doc'],
                section=chunk.get('section', ''),
                original_score=chunk['score'],
                rerank_score=float(rerank_score),
                metadata=chunk.get('metadata', {})
            ))
        
        # Sort by rerank score (descending)
        reranked.sort(key=lambda x: x.rerank_score, reverse=True)
        
        # Return top_k
        top_results = reranked[:top_k]
        
        logger.debug(
            f"Re-ranked {len(chunks)} chunks, returning top {len(top_results)}. "
            f"Score range: {top_results[0].rerank_score:.3f} - {top_results[-1].rerank_score:.3f}"
        )
        
        return top_results
    
    def rerank_with_fusion(
        self,
        query: str,
        chunks: List[dict],
        top_k: int = 5,
        fusion_weight: float = 0.5
    ) -> List[RerankResult]:
        """
        Re-rank with score fusion (combine original + rerank scores).
        
        Args:
            query: Search query
            chunks: Retrieved chunks
            top_k: Number to return
            fusion_weight: Weight for rerank score (0-1), 
                          1.0 = only rerank, 0.0 = only original
            
        Returns:
            Re-ranked chunks with fused scores
        """
        reranked = self.rerank(query, chunks, top_k=len(chunks))
        
        # Normalize scores to 0-1 range
        if reranked:
            # Normalize original scores
            orig_scores = [r.original_score for r in reranked]
            orig_min, orig_max = min(orig_scores), max(orig_scores)
            orig_range = orig_max - orig_min if orig_max > orig_min else 1.0
            
            # Normalize rerank scores
            rerank_scores = [r.rerank_score for r in reranked]
            rerank_min, rerank_max = min(rerank_scores), max(rerank_scores)
            rerank_range = rerank_max - rerank_min if rerank_max > rerank_min else 1.0
            
            # Fuse scores
            for result in reranked:
                norm_orig = (result.original_score - orig_min) / orig_range
                norm_rerank = (result.rerank_score - rerank_min) / rerank_range
                
                fused_score = (
                    (1 - fusion_weight) * norm_orig + 
                    fusion_weight * norm_rerank
                )
                result.rerank_score = fused_score
            
            # Re-sort by fused score
            reranked.sort(key=lambda x: x.rerank_score, reverse=True)
        
        return reranked[:top_k]


def convert_to_chunk_dict(rerank_result: RerankResult) -> dict:
    """Convert RerankResult back to chunk dict format."""
    return {
        'chunk_id': rerank_result.chunk_id,
        'text': rerank_result.text,
        'source_doc': rerank_result.source_doc,
        'section': rerank_result.section,
        'score': rerank_result.rerank_score,
        'original_score': rerank_result.original_score,
        'metadata': rerank_result.metadata
    }
