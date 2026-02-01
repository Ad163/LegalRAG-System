"""
Test embedding generation and integration.
"""

import asyncio
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))

from src.generation.embedder import EmbeddingGenerator, get_embedding_generator
from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db
from src.utils.models import DocumentChunk
from src.utils.database import get_db_session
from sqlalchemy import select


def test_embedding_generator():
    """Test basic embedding generation."""
    print("\n" + "=" * 60)
    print("TESTING EMBEDDING GENERATOR")
    print("=" * 60 + "\n")
    
    # Initialize generator
    print("Initializing EmbeddingGenerator...")
    embedder = EmbeddingGenerator()
    
    # Display model info
    info = embedder.get_model_info()
    print("\nModel Information:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    # Test single embedding
    print("\n--- Test Single Embedding ---")
    text = "This is a confidentiality clause in an employment agreement."
    embedding = embedder.generate_embedding(text)
    
    print(f"Input text: {text}")
    print(f"Embedding shape: {embedding.shape}")
    print(f"Embedding dtype: {embedding.dtype}")
    print(f"First 5 values: {embedding[:5]}")
    print(f"L2 norm: {np.linalg.norm(embedding):.4f} (should be ~1.0 for normalized)")
    
    # Test batch embeddings
    print("\n--- Test Batch Embeddings ---")
    texts = [
        "Employee shall not disclose confidential information.",
        "The base salary shall be $150,000 per annum.",
        "This agreement may be terminated with 30 days notice.",
        "Employee acknowledges receipt of the employee handbook."
    ]
    
    embeddings = embedder.generate_embeddings_batch(texts, batch_size=2, show_progress=False)
    
    print(f"Generated {len(embeddings)} embeddings")
    print(f"Each embedding shape: {embeddings[0].shape}")
    
    # Test similarity
    print("\n--- Test Similarity Computation ---")
    text1 = "Confidentiality agreement"
    text2 = "Non-disclosure clause"
    text3 = "Salary compensation"
    
    emb1 = embedder.generate_embedding(text1)
    emb2 = embedder.generate_embedding(text2)
    emb3 = embedder.generate_embedding(text3)
    
    sim_12 = embedder.compute_similarity(emb1, emb2)
    sim_13 = embedder.compute_similarity(emb1, emb3)
    
    print(f"Similarity('{text1}', '{text2}'): {sim_12:.4f}")
    print(f"Similarity('{text1}', '{text3}'): {sim_13:.4f}")
    print(f"Expected: Similar concepts should have higher similarity")
    
    # Verify dimensions
    assert embedding.shape == (384,), f"Wrong embedding dimension: {embedding.shape}"
    assert len(embeddings) == len(texts), f"Wrong number of embeddings"
    assert all(emb.shape == (384,) for emb in embeddings), "Inconsistent embedding dimensions"
    
    print("\n" + "=" * 60)
    print("[SUCCESS] Embedding generator tests passed!")
    print("=" * 60)


async def test_integrated_pipeline():
    """Test full pipeline with embeddings."""
    print("\n" + "=" * 60)
    print("TESTING INTEGRATED PIPELINE WITH EMBEDDINGS")
    print("=" * 60 + "\n")
    
    await init_db()
    
    try:
        # Sample contract
        contract_text = """EMPLOYMENT AGREEMENT

1. EMPLOYMENT

1.1 Position. Employer hereby employs Employee as a Senior Engineer.

1.2 Confidentiality. Employee shall not disclose confidential information.

2. COMPENSATION

2.1 Base Salary. Annual base salary of $180,000.

2.2 Benefits. Employee shall receive health insurance and 401k."""

        file_content = contract_text.encode('utf-8')
        
        metadata = {
            'jurisdiction': 'US-CA',
            'document_type': 'employment_contract',
        }
        
        # Upload with auto_chunk=True and auto_embed=True
        print("Uploading document with auto_chunk=True, auto_embed=True...")
        ingestion = DocumentIngestion(
            storage_path="data/raw",
            auto_chunk=True,
            auto_embed=True
        )
        
        success, error, doc_id = await ingestion.ingest_document(
            filename="test_embed_contract.txt",
            file_content=file_content,
            metadata=metadata
        )
        
        if not success:
            print(f"ERROR: {error}")
            return
        
        print(f"Uploaded: {doc_id}\n")
        
        # Wait for processing
        await asyncio.sleep(3)
        
        # Check status
        status = await ingestion.get_document_status(doc_id)
        print(f"Status: {status['status']}")
        print(f"Chunks: {status['chunks_created']}\n")
        
        # Retrieve chunks with embeddings
        async with get_db_session() as session:
            result = await session.execute(
                select(DocumentChunk)
                .where(DocumentChunk.doc_id == doc_id)
                .order_by(DocumentChunk.chunk_index)
            )
            chunks = result.scalars().all()
        
        print(f"Retrieved {len(chunks)} chunks:\n")
        
        # Check embeddings
        chunks_with_embeddings = 0
        for chunk in chunks:
            has_embedding = chunk.embedding is not None and len(chunk.embedding) > 0
            if has_embedding:
                chunks_with_embeddings += 1
            
            print(f"Chunk {chunk.chunk_index}:")
            print(f"  Section: {chunk.section_reference}")
            print(f"  Text: {chunk.chunk_text[:60]}...")
            print(f"  Embedding: {'YES' if has_embedding else 'NO'}")
            if has_embedding:
                embedding_array = np.array(chunk.embedding)
                print(f"  Embedding dim: {len(chunk.embedding)}")
                print(f"  Embedding norm: {np.linalg.norm(embedding_array):.4f}")
            print()
        
        print("=" * 60)
        print(f"RESULTS:")
        print(f"  Total chunks: {len(chunks)}")
        print(f"  Chunks with embeddings: {chunks_with_embeddings}")
        print(f"  Coverage: {chunks_with_embeddings/len(chunks)*100:.1f}%")
        
        if chunks_with_embeddings == len(chunks):
            print("\n[SUCCESS] All chunks have embeddings!")
        else:
            print(f"\n[WARNING] Only {chunks_with_embeddings}/{len(chunks)} chunks have embeddings")
        
        print("=" * 60)
        
    finally:
        await close_db()


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print(" " * 15 + "EMBEDDING GENERATION TEST SUITE")
    print("=" * 70)
    
    # Test 1: Basic embedding generator
    test_embedding_generator()
    
    # Test 2: Integrated pipeline
    print("\n")
    asyncio.run(test_integrated_pipeline())
    
    print("\n" + "=" * 70)
    print(" " * 20 + "ALL TESTS COMPLETE")
    print("=" * 70 + "\n")
