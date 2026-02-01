"""
Answer Generation Module.
Implements RAG (Retrieval Augmented Generation) for question answering.
"""

from src.generation.answer_generator import AnswerGenerator, Answer, Citation
from src.generation.llm_client import (
    get_llm_client,
    GeminiClient,
    OpenAIClient,
    LLMResponse
)

__all__ = [
    'AnswerGenerator',
    'Answer',
    'Citation',
    'get_llm_client',
    'GeminiClient',
    'OpenAIClient',
    'LLMResponse'
]
 
