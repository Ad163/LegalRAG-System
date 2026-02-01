"""
Answer generation module implementing RAG (Retrieval Augmented Generation).
Combines hybrid retrieval with LLM generation for question answering.
"""

import logging
import re
import hashlib
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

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
    RAG-based answer generator with caching and speed optimizations.
    Uses hybrid retrieval + LLM for grounded question answering.
    """
    
    # Simple in-memory cache for repeated questions (TTL: 1 hour)
    _answer_cache: Dict[str, tuple[Answer, datetime]] = {}
    _cache_ttl_seconds = 3600
    
    def __init__(
        self,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        retrieval_alpha: float = 0.5,
        retrieval_top_k: int = 5,
        enable_reranking: bool = False,
        temperature: float = 0.3,
        max_tokens: int = 1024,
        enable_cache: bool = True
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
            enable_cache: Whether to cache answers for repeated questions
        """
        self.llm_client = get_llm_client(provider=llm_provider, model=llm_model)
        self.retriever = HybridRetriever(alpha=retrieval_alpha, enable_reranking=enable_reranking)
        self.retrieval_top_k = retrieval_top_k
        self.enable_reranking = enable_reranking
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.enable_cache = enable_cache
        
        logger.info(
            f"Initialized AnswerGenerator with {self.llm_client.model_name} "
            f"(provider={self.llm_client.provider}, alpha={retrieval_alpha}, "
            f"top_k={retrieval_top_k}, reranking={enable_reranking}, cache={enable_cache})"
        )
    
    async def initialize_retrieval(self):
        """Initialize BM25 index for retrieval."""
        await self.retriever.initialize_bm25()
        logger.info("Retrieval system initialized")
    
    @staticmethod
    def _get_cache_key(question: str, filters: Optional[Dict] = None) -> str:
        """Generate cache key from question and filters."""
        cache_data = f"{question.strip().lower()}|{str(filters or {})}"
        return hashlib.md5(cache_data.encode()).hexdigest()
    
    def _get_cached_answer(self, cache_key: str) -> Optional[Answer]:
        """Get answer from cache if valid and not expired."""
        if not self.enable_cache or cache_key not in self._answer_cache:
            return None
        
        answer, timestamp = self._answer_cache[cache_key]
        age_seconds = (datetime.now() - timestamp).total_seconds()
        
        if age_seconds > self._cache_ttl_seconds:
            # Cache expired
            del self._answer_cache[cache_key]
            return None
        
        logger.info(f"Cache HIT: {cache_key[:8]}... (age: {age_seconds:.0f}s)")
        return answer
    
    def _cache_answer(self, cache_key: str, answer: Answer):
        """Store answer in cache."""
        if self.enable_cache:
            self._answer_cache[cache_key] = (answer, datetime.now())
            logger.debug(f"Cached answer: {cache_key[:8]}... (cache size: {len(self._answer_cache)})")
    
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
        
        # System prompt for legal RAG - optimized for speed and directness
        system_prompt = """Legal document assistant. Answer directly using ONLY provided documents.

RULES:
1. Answer directly, confidently - no hedging phrases
2. Cite sources: [Document N]
3. Quote exact text for amounts, dates, terms
4. If info missing: "Not in provided documents"
5. Be concise

STYLE: Direct, professional, natural citations."""

        # User prompt - minimal tokens
        user_prompt = f"""DOCUMENTS:
{contexts_text}

Q: {question}

A (with [Document N] citations):"""

        return system_prompt, user_prompt
    
    def _calculate_confidence(
        self,
        contexts: List[SearchResult],
        llm_response: LLMResponse
    ) -> float:
        """
        Calculate confidence score for generated answer.
        
        Uses weighted approach:
        - 40% retrieval quality (how relevant were retrieved chunks)
        - 40% answer quality (directness, confidence, lack of hedging)
        - 20% citation quality (multiple sources, specific sections)
        
        Args:
            contexts: Retrieved contexts
            llm_response: LLM response
            
        Returns:
            Confidence score (0-1)
        """
        if not contexts:
            return 0.0
        
        # === 1. RETRIEVAL QUALITY (40%) ===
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
        
        retrieval_quality = avg_retrieval_score * 0.4
        
        # === 2. ANSWER QUALITY (40%) ===
        response_lower = llm_response.text.lower()
        response_text = llm_response.text
        
        # 2a. Check for uncertainty/refusal (strong penalty)
        uncertainty_phrases = [
            "not in the provided documents",
            "not in the documents",
            "information is not",
            "cannot determine",
            "not found",
            "not mentioned",
            "does not contain",
            "insufficient information"
        ]
        has_uncertainty = any(phrase in response_lower for phrase in uncertainty_phrases)
        
        # 2b. Check for hedging language (moderate penalty)
        hedging_phrases = [
            "may be", "might be", "could be", "possibly", "perhaps",
            "it seems", "appears to", "likely", "probably", "suggests that",
            "it is unclear", "ambiguous", "uncertain"
        ]
        hedging_count = sum(1 for phrase in hedging_phrases if phrase in response_lower)
        
        # 2c. Check for direct, confident language (bonus)
        direct_indicators = [
            response_text.strip().endswith('.') and not response_text.strip().endswith('?'),
            len(response_text.split()) >= 10,  # Substantive answer
            bool(re.search(r'\[Document \d+\]', response_text)),  # Has citations
        ]
        directness_bonus = sum(direct_indicators) / len(direct_indicators)
        
        # 2d. Calculate answer quality score
        if has_uncertainty:
            answer_quality = 0.1  # Very low confidence for refusals
        else:
            # Start at 0.8 (good baseline), penalize hedging, add directness bonus
            base_quality = 0.8
            hedging_penalty = min(hedging_count * 0.1, 0.4)  # Max -0.4 for excessive hedging
            answer_quality_raw = base_quality - hedging_penalty + (directness_bonus * 0.2)
            answer_quality = max(0.0, min(1.0, answer_quality_raw)) * 0.4
        
        # === 3. CITATION QUALITY (20%) ===
        # 3a. Multiple sources (better than single source)
        unique_sources = len(set(ctx.source_doc for ctx in contexts))
        source_diversity = min(unique_sources / 3, 1.0)  # Optimal is 3+ sources
        
        # 3b. Section specificity (has section info vs generic)
        sections_with_info = sum(1 for ctx in contexts if ctx.section)
        section_specificity = sections_with_info / len(contexts)
        
        # 3c. Calculate citation quality
        citation_quality = ((source_diversity * 0.6) + (section_specificity * 0.4)) * 0.2
        
        # === FINAL CONFIDENCE SCORE ===
        total_confidence = retrieval_quality + answer_quality + citation_quality
        
        return min(total_confidence, 1.0)
    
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
        Generate answer for a question using RAG with caching.
        
        Args:
            question: User question
            filters: Optional metadata filters for retrieval
            include_context: Whether to include retrieved context in response
            
        Returns:
            Answer with citations and metadata
        """
        # Check cache first
        cache_key = self._get_cache_key(question, filters)
        cached_answer = self._get_cached_answer(cache_key)
        if cached_answer:
            return cached_answer
        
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
            answer = Answer(
                question=question,
                answer="I couldn't find any relevant information in the documents to answer this question.",
                answer_html="<p>I couldn't find any relevant information in the documents to answer this question.</p>",
                citations=[],
                confidence=0.0,
                model=self.llm_client.model_name,
                provider=self.llm_client.provider,
                retrieval_time_ms=retrieval_time_ms,
                generation_time_ms=0,
                total_chunks_retrieved=0
            )
            self._cache_answer(cache_key, answer)
            return answer
        
        # Step 2: Build prompt (optimized for speed)
        system_prompt, user_prompt = self._build_rag_prompt(question, contexts)
        
        # Step 3: Generate answer with timeout
        generation_start = datetime.now()
        
        try:
            llm_response = await self.llm_client.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                timeout=settings.llm_timeout_seconds
            )
        except TimeoutError as e:
            logger.error(f"LLM generation timeout: {e}")
            # Return partial answer with low confidence (don't cache)
            return Answer(
                question=question,
                answer="Generation timed out. Please try again or simplify the question.",
                answer_html="<p>Generation timed out. Please try again or simplify the question.</p>",
                citations=[],
                confidence=0.0,
                model=self.llm_client.model_name,
                provider=self.llm_client.provider,
                retrieval_time_ms=retrieval_time_ms,
                generation_time_ms=(datetime.now() - generation_start).total_seconds() * 1000,
                total_chunks_retrieved=len(contexts),
                metadata={"error": "timeout"}
            )
        
        generation_time_ms = (datetime.now() - generation_start).total_seconds() * 1000
        
        logger.info(
            f"Generated answer in {generation_time_ms:.1f}ms "
            f"({llm_response.completion_tokens} tokens, {self.llm_client.provider})"
        )
        
        # Step 4: Calculate confidence and create citations
        confidence = self._calculate_confidence(contexts, llm_response)
        citations = self._create_citations(contexts)
        
        # Step 5: Create HTML version with clickable links
        answer_html = self._create_html_answer(llm_response.text, citations)
        
        total_time_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        answer = Answer(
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
                "llm_metadata": llm_response.metadata,
                "cached": False
            }
        )
        
        # Cache the answer
        self._cache_answer(cache_key, answer)
        
        return answer
