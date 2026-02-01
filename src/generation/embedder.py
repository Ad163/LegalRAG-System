# Embedding Generation Module
"""
Generate vector embeddings for text chunks using sentence-transformers.
Optimized for legal/compliance domain with batch processing.
"""

from typing import List, Optional, Union
import logging
import numpy as np
from pathlib import Path

from sentence_transformers import SentenceTransformer
import torch

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """
    Generate semantic embeddings for text using sentence-transformers.
    
    Uses all-MiniLM-L6-v2 model:
    - Embedding dimension: 384
    - Max sequence length: 256 tokens
    - Optimized for semantic similarity
    """
    
    DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIM = 384
    MAX_SEQ_LENGTH = 256
    
    def __init__(
        self, 
        model_name: str = DEFAULT_MODEL,
        cache_dir: Optional[str] = None,
        device: Optional[str] = None
    ):
        """
        Initialize embedding generator.
        
        Args:
            model_name: HuggingFace model identifier
            cache_dir: Directory to cache model files
            device: Device to use ('cuda', 'cpu', or None for auto-detect)
        """
        self.model_name = model_name
        self.cache_dir = Path(cache_dir) if cache_dir else Path("data/.cache/models")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Auto-detect device if not specified
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        logger.info(f"Initializing embedding model: {model_name}")
        logger.info(f"Device: {self.device}")
        logger.info(f"Cache directory: {self.cache_dir}")
        
        # Load model
        try:
            self.model = SentenceTransformer(
                model_name,
                cache_folder=str(self.cache_dir),
                device=self.device
            )
            logger.info(f"Model loaded successfully. Embedding dimension: {self.EMBEDDING_DIM}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as numpy array (384 dimensions)
        """
        if not text or not text.strip():
            logger.warning("Empty text provided, returning zero vector")
            return np.zeros(self.EMBEDDING_DIM, dtype=np.float32)
        
        try:
            # Generate embedding
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True  # L2 normalization for cosine similarity
            )
            
            return embedding.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise
    
    def generate_embeddings_batch(
        self, 
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = True
    ) -> List[np.ndarray]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of input texts
            batch_size: Batch size for processing
            show_progress: Whether to show progress bar
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            logger.warning("Empty text list provided")
            return []
        
        # Filter out empty texts and keep track of indices
        valid_texts = []
        valid_indices = []
        
        for i, text in enumerate(texts):
            if text and text.strip():
                valid_texts.append(text)
                valid_indices.append(i)
        
        if not valid_texts:
            logger.warning("All texts are empty, returning zero vectors")
            return [np.zeros(self.EMBEDDING_DIM, dtype=np.float32) for _ in texts]
        
        logger.info(f"Generating embeddings for {len(valid_texts)} texts (batch_size={batch_size})")
        
        try:
            # Generate embeddings in batches
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=show_progress,
                normalize_embeddings=True
            )
            
            # Convert to list of arrays
            embeddings = [emb.astype(np.float32) for emb in embeddings]
            
            # Fill in zero vectors for empty texts
            result = []
            valid_idx = 0
            
            for i in range(len(texts)):
                if i in valid_indices:
                    result.append(embeddings[valid_idx])
                    valid_idx += 1
                else:
                    result.append(np.zeros(self.EMBEDDING_DIM, dtype=np.float32))
            
            logger.info(f"Successfully generated {len(result)} embeddings")
            return result
            
        except Exception as e:
            logger.error(f"Batch embedding generation failed: {e}")
            raise
    
    def compute_similarity(
        self, 
        embedding1: np.ndarray, 
        embedding2: np.ndarray
    ) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (0-1)
        """
        # Embeddings are already L2-normalized, so dot product = cosine similarity
        similarity = np.dot(embedding1, embedding2)
        return float(similarity)
    
    def compute_similarities_batch(
        self,
        query_embedding: np.ndarray,
        embeddings: List[np.ndarray]
    ) -> List[float]:
        """
        Compute similarities between query and multiple embeddings.
        
        Args:
            query_embedding: Query embedding vector
            embeddings: List of embedding vectors to compare
            
        Returns:
            List of similarity scores
        """
        # Stack embeddings into matrix
        embedding_matrix = np.vstack(embeddings)
        
        # Compute dot products (cosine similarities for normalized vectors)
        similarities = np.dot(embedding_matrix, query_embedding)
        
        return similarities.tolist()
    
    def get_model_info(self) -> dict:
        """
        Get information about the loaded model.
        
        Returns:
            Dictionary with model metadata
        """
        return {
            'model_name': self.model_name,
            'embedding_dim': self.EMBEDDING_DIM,
            'max_seq_length': self.MAX_SEQ_LENGTH,
            'device': self.device,
            'cache_dir': str(self.cache_dir),
            'model_loaded': self.model is not None
        }


# Singleton instance for reuse across the application
_embedding_generator: Optional[EmbeddingGenerator] = None


def get_embedding_generator() -> EmbeddingGenerator:
    """
    Get or create the singleton embedding generator instance.
    
    Returns:
        EmbeddingGenerator instance
    """
    global _embedding_generator
    
    if _embedding_generator is None:
        logger.info("Initializing singleton embedding generator")
        _embedding_generator = EmbeddingGenerator()
    
    return _embedding_generator
