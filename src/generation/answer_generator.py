"""
Answer generation module implementing RAG (Retrieval Augmented Generation).
Combines hybrid retrieval with LLM generation for question answering.
"""

import logging
import re
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

from src.generation.llm_client import get_llm_client, LLMResponse
from src.retrieval.retriever import HybridRetriever, SearchResult
from src.utils.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Citation:
    """Source citation for generated answer."""
    citation_number: int
    chunk_id: str
    source_doc: str
    section: Optional[str]
    text: str
    score: float


@dataclass
class Answer:
    """Generated answer with sources and metadata."""
    question: str
    answer: str
    answer_html: str
    citations: List[Citation]
    confidence: float
    model: str
    provider: str
    retrieval_time_ms: float
    generation_time_ms: float
    total_chunks_retrieved: int
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class AnswerGenerator:
    """
    RAG-based answer generator.
    Uses hybrid retrieval + LLM for grounded question answering.
    """
    
    def __init__(
        self,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        retrieval_alpha: float = 0.5,
        retrieval_top_k: int = 5,
        enable_reranking: bool = False,
        temperature: float = 0.3,
        max_tokens: int = 1024
    ):
        """
        Initialize answer generator.
        
        Args:
            llm_provider: LLM provider ('gemini', 'openai', 'ollama')
            llm_model: Model name
            retrieval_alpha: BM25 vs vector weighting (0-1)
            retrieval_top_k: Number of chunks to retrieve
            enable_reranking: Whether to use cross-encoder reranking
            temperature: LLM temperature for generation
            max_tokens: Maximum tokens in response
        """
        self.llm_client = get_llm_client(provider=llm_provider, model=llm_model)
        self.retriever = HybridRetriever(alpha=retrieval_alpha, enable_reranking=enable_reranking)
        self.retrieval_top_k = retrieval_top_k
        self.enable_reranking = enable_reranking
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        logger.info(
            f"Initialized AnswerGenerator with {self.llm_client.model_name} "
            f"(alpha={retrieval_alpha}, top_k={retrieval_top_k}, reranking={enable_reranking})"
        )
    
    async def initialize_retrieval(self):
        """Initialize BM25 index for retrieval."""
        await self.retriever.initialize_bm25()
        logger.info("Retrieval system initialized")
    
    def _build_rag_prompt(
        self,
        question: str,
        contexts: List[SearchResult]
    ) -> tuple[str, str]:
        """
        Build RAG prompt with retrieved contexts.
        
        Args:
            question: User question
            contexts: Retrieved document chunks
            
        Returns:
            (system_prompt, user_prompt) tuple
        """
        # Build context section
        context_parts = []
        for i, ctx in enumerate(contexts, 1):
            section_ref = f" (Section {ctx.section})" if ctx.section else ""
            context_parts.append(
                f"[Document {i}]{section_ref}\n"
                f"Source: {ctx.source_doc}\n"
                f"Content: {ctx.text}\n"
            )
        
        contexts_text = "\n".join(context_parts)
        
        # System prompt for legal RAG - optimized for directness
        system_prompt = """You are a legal document assistant. Answer questions directly using ONLY the provided documents.

CRITICAL RULES:
1. Answer directly - avoid phrases like "based on the provided documents", "according to the excerpts"
2. State facts confidently when clearly present in the documents
3. Use [Document N] citations but integrate them naturally
4. Only express uncertainty if information is truly missing or ambiguous
5. Be concise - avoid unnecessary hedging or verbose explanations
6. Quote exact text for specific clauses, amounts, dates, or terms
7. If information is not in the documents, state clearly: "This information is not in the provided documents"

ANSWER STYLE:
- Direct and confident for clear facts
- Concise without sacrificing accuracy  
- Professional legal tone without being overly cautious
- Natural citations (e.g., "The license fee is $50,000 [Document 1]" not "According to Document 1, the license fee appears to be $50,000")"""

        # User prompt with context and question - streamlined
        user_prompt = f"""DOCUMENT EXCERPTS:
{contexts_text}

QUESTION: {question}

Provide a direct, confident answer using the documents above. Cite sources with [Document N] notation."""

        return system_prompt, user_prompt
    
    def _calculate_confidence(
        self,
        contexts: List[SearchResult],
        llm_response: LLMResponse
    ) -> float:
        """
        Calculate confidence score for generated answer.
        
        Args:
            contexts: Retrieved contexts
            llm_response: LLM response
            
        Returns:
            Confidence score (0-1)
        """
        if not contexts:
            return 0.0
        
        # Get retrieval scores and normalize if using reranker
        scores = [ctx.score for ctx in contexts]
        
        if self.enable_reranking:
            # Cross-encoder scores can be any range - normalize to 0-1
            min_score = min(scores)
            max_score = max(scores)
            score_range = max_score - min_score
            
            if score_range > 0:
                normalized_scores = [(s - min_score) / score_range for s in scores]
                avg_retrieval_score = sum(normalized_scores) / len(normalized_scores)
            else:
                avg_retrieval_score = 0.5
        else:
            # Hybrid scores are already 0-1
            avg_retrieval_score = sum(scores) / len(scores)
        
        # Check if LLM indicated uncertainty (updated for new prompt style)
        uncertainty_phrases = [
            "not in the provided documents",
            "not in the documents",
            "information is not",
            "cannot determine",
            "not found",
            "not mentioned",
            "does not contain",
            "unclear",
            "ambiguous"
        ]
        
        response_lower = llm_response.text.lower()
        has_uncertainty = any(phrase in response_lower for phrase in uncertainty_phrases)
        
        # Adjust confidence based on uncertainty
        confidence = avg_retrieval_score
        if has_uncertainty:
            confidence *= 0.5
        
        return min(confidence, 1.0)
    
    def _create_citations(self, contexts: List[SearchResult]) -> List[Citation]:
        """Convert search results to citations with numbering."""
        return [
            Citation(
                citation_number=i + 1,
                chunk_id=ctx.chunk_id,
                source_doc=ctx.source_doc,
                section=ctx.section,
                text=ctx.text[:500],  # Truncate long texts
                score=ctx.score
            )
            for i, ctx in enumerate(contexts)
        ]
    
    def _create_html_answer(self, answer_text: str, citations: List[Citation]) -> str:
        """
        Convert answer text with [Document N] references to HTML with clickable links.
        
        Args:
            answer_text: Plain text answer with [Document N] references
            citations: List of citations with citation numbers
            
        Returns:
            HTML formatted answer with clickable citation links
        """
        html = answer_text
        
        # Find all [Document N] patterns and replace with HTML links
        def replace_citation(match):
            doc_num = int(match.group(1))
            if doc_num <= len(citations):
                citation = citations[doc_num - 1]
                return (
                    f'<a href="#citation-{doc_num}" '
                    f'class="citation-link" '
                    f'data-chunk="{citation.chunk_id}" '
                    f'data-source="{citation.source_doc}" '
                    f'data-section="{citation.section or ""}" '
                    f'title="Section {citation.section}: {citation.text[:100]}...">'
                    f'[Document {doc_num}]</a>'
                )
            return match.group(0)  # Return original if citation not found
        
        html = re.sub(r'\[Document (\d+)\]', replace_citation, html)
        
        return html
    
    async def generate_answer(
        self,
        question: str,
        filters: Optional[Dict] = None,
        include_context: bool = True
    ) -> Answer:
        """
        Generate answer for a question using RAG.
        
        Args:
            question: User question
            filters: Optional metadata filters for retrieval
            include_context: Whether to include retrieved context in response
            
        Returns:
            Answer with citations and metadata
        """
        start_time = datetime.now()
        
        # Step 1: Retrieve relevant chunks
        retrieval_start = datetime.now()
        
        contexts = await self.retriever.search(
            query=question,
            top_k=self.retrieval_top_k,
            filters=filters,
            return_details=True
        )
        
        retrieval_time_ms = (datetime.now() - retrieval_start).total_seconds() * 1000
        
        logger.info(
            f"Retrieved {len(contexts)} chunks in {retrieval_time_ms:.1f}ms "
            f"(avg score: {sum(c.score for c in contexts)/len(contexts) if contexts else 0:.3f})"
        )
        
        # Handle no results
        if not contexts:
            return Answer(
                question=question,
                answer="I couldn't find any relevant information in the documents to answer this question.",
                answer_html="<p>I couldn't find any relevant information in the documents to answer this question.</p>",
                citations=[],
                confidence=0.0,
                model=self.llm_client.model_name,
                provider="gemini",
                retrieval_time_ms=retrieval_time_ms,
                generation_time_ms=0,
                total_chunks_retrieved=0
            )
        
        # Step 2: Build prompt
        system_prompt, user_prompt = self._build_rag_prompt(question, contexts)
        
        # Step 3: Generate answer
        generation_start = datetime.now()
        
        llm_response = await self.llm_client.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        
        generation_time_ms = (datetime.now() - generation_start).total_seconds() * 1000
        
        logger.info(
            f"Generated answer in {generation_time_ms:.1f}ms "
            f"({llm_response.completion_tokens} tokens)"
        )
        
        # Step 4: Calculate confidence and create citations
        confidence = self._calculate_confidence(contexts, llm_response)
        citations = self._create_citations(contexts)
        
        # Step 5: Create HTML version with clickable links
        answer_html = self._create_html_answer(llm_response.text, citations)
        
        total_time_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        return Answer(
            question=question,
            answer=llm_response.text,
            answer_html=answer_html,
            citations=citations,
            confidence=confidence,
            model=llm_response.model,
            provider=llm_response.provider,
            retrieval_time_ms=retrieval_time_ms,
            generation_time_ms=generation_time_ms,
            total_chunks_retrieved=len(contexts),
            prompt_tokens=llm_response.prompt_tokens,
            completion_tokens=llm_response.completion_tokens,
            metadata={
                "total_time_ms": total_time_ms,
                "retrieval_alpha": self.retriever.alpha,
                "llm_metadata": llm_response.metadata
            }
        )
