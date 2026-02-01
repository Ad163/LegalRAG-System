"""
Unit tests for embedding generation module.
"""

import pytest
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.embedder import EmbeddingGenerator


def test_embedding_generator_initialization():
    """Test that embedding generator initializes correctly."""
    embedder = EmbeddingGenerator()
    
    info = embedder.get_model_info()
    
    assert info['model_name'] == "sentence-transformers/all-MiniLM-L6-v2"
    assert info['embedding_dim'] == 384
    assert info['device'] in ['cuda', 'cpu']
    assert info['model_loaded'] is True


def test_single_embedding_generation():
    """Test generating embedding for single text."""
    embedder = EmbeddingGenerator()
    
    text = "This is a confidentiality clause in an employment contract."
    embedding = embedder.generate_embedding(text)
    
    # Check shape
    assert embedding.shape == (384,), f"Wrong shape: {embedding.shape}"
    
    # Check dtype
    assert embedding.dtype == np.float32
    
    # Check normalization (L2 norm should be ~1.0)
    norm = np.linalg.norm(embedding)
    assert 0.99 <= norm <= 1.01, f"Not normalized: {norm}"


def test_batch_embedding_generation():
    """Test generating embeddings for multiple texts."""
    embedder = EmbeddingGenerator()
    
    texts = [
        "Employee shall not disclose confidential information.",
        "The base salary shall be $150,000 per year.",
        "This agreement may be terminated with 30 days notice.",
        "Employee is entitled to health and dental benefits."
    ]
    
    embeddings = embedder.generate_embeddings_batch(texts, batch_size=2, show_progress=False)
    
    # Check count
    assert len(embeddings) == len(texts)
    
    # Check each embedding
    for emb in embeddings:
        assert emb.shape == (384,)
        assert emb.dtype == np.float32
        norm = np.linalg.norm(emb)
        assert 0.99 <= norm <= 1.01


def test_empty_text_handling():
    """Test handling of empty texts."""
    embedder = EmbeddingGenerator()
    
    # Single empty text
    embedding = embedder.generate_embedding("")
    assert embedding.shape == (384,)
    assert np.allclose(embedding, np.zeros(384))
    
    # Batch with some empty texts
    texts = ["Valid text", "", "Another valid text", ""]
    embeddings = embedder.generate_embeddings_batch(texts, show_progress=False)
    
    assert len(embeddings) == 4
    assert not np.allclose(embeddings[0], np.zeros(384))  # Valid
    assert np.allclose(embeddings[1], np.zeros(384))      # Empty
    assert not np.allclose(embeddings[2], np.zeros(384))  # Valid
    assert np.allclose(embeddings[3], np.zeros(384))      # Empty


def test_semantic_similarity():
    """Test that semantically similar texts have higher similarity."""
    embedder = EmbeddingGenerator()
    
    # Similar texts
    text1 = "Confidentiality agreement"
    text2 = "Non-disclosure clause"
    
    # Different text
    text3 = "Salary compensation"
    
    emb1 = embedder.generate_embedding(text1)
    emb2 = embedder.generate_embedding(text2)
    emb3 = embedder.generate_embedding(text3)
    
    # Compute similarities
    sim_12 = embedder.compute_similarity(emb1, emb2)
    sim_13 = embedder.compute_similarity(emb1, emb3)
    
    # Similar concepts should have higher similarity
    assert sim_12 > sim_13, \
        f"Similar texts should score higher: {sim_12} vs {sim_13}"
    
    # All similarities should be in valid range [0, 1]
    assert 0 <= sim_12 <= 1
    assert 0 <= sim_13 <= 1


def test_batch_similarity_computation():
    """Test computing similarities between query and multiple embeddings."""
    embedder = EmbeddingGenerator()
    
    query_text = "Employee confidentiality requirements"
    texts = [
        "Non-disclosure agreement terms",
        "Salary and compensation details",
        "Termination notice period",
        "Confidential information protection"
    ]
    
    query_emb = embedder.generate_embedding(query_text)
    embeddings = embedder.generate_embeddings_batch(texts, show_progress=False)
    
    similarities = embedder.compute_similarities_batch(query_emb, embeddings)
    
    # Check count
    assert len(similarities) == len(texts)
    
    # Check valid range
    for sim in similarities:
        assert 0 <= sim <= 1
    
    # Confidentiality-related texts should have higher similarity
    # (texts[0] and texts[3] are about confidentiality)
    assert similarities[0] > similarities[1]  # NDA > Salary
    assert similarities[3] > similarities[2]  # Confidential > Termination


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
