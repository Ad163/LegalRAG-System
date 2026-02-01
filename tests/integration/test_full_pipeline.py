"""
Integration test for complete pipeline with embeddings.
Tests: Upload → Extract → Chunk → Embed → Store
"""

import asyncio
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db
from src.utils.models import DocumentChunk
from src.utils.database import get_db_session
from sqlalchemy import select
import numpy as np


@pytest.mark.asyncio
async def test_full_pipeline_with_embeddings():
    """Test complete document processing pipeline with embeddings."""
    
    await init_db()
    
    try:
        # Sample employment contract
        contract_text = """EMPLOYMENT AGREEMENT

1. EMPLOYMENT

1.1 Position. Employer hereby employs Employee as a Senior Software Engineer at Company.

1.2 Duties. Employee shall perform duties customarily associated with the position of Senior Software Engineer.

2. COMPENSATION

2.1 Base Salary. Employer shall pay Employee an annual base salary of $180,000.

2.2 Benefits. Employee shall be entitled to health insurance and retirement benefits.

3. CONFIDENTIALITY

3.1 Confidential Information. Employee acknowledges that during employment, Employee will have access to Confidential Information.

3.2 Non-Disclosure. Employee agrees not to disclose any Confidential Information to third parties."""

        file_content = contract_text.encode('utf-8')
        
        metadata = {
            'jurisdiction': 'US-CA',
            'document_type': 'employment_contract',
            'effective_date': '2024-01-01',
        }
        
        # Initialize ingestion with auto_chunk=True and auto_embed=True
        ingestion = DocumentIngestion(
            storage_path="data/raw",
            auto_chunk=True,
            auto_embed=True
        )
        
        # Ingest document
        success, error, doc_id = await ingestion.ingest_document(
            filename="test_full_pipeline.txt",
            file_content=file_content,
            metadata=metadata
        )
        
        assert success, f"Upload failed: {error}"
        assert doc_id is not None
        print(f"\n✓ Document uploaded: {doc_id}")
        
        # Wait for async processing
        await asyncio.sleep(2)
        
        # Check document status
        status = await ingestion.get_document_status(doc_id)
        assert status is not None
        assert status['status'] == 'completed', f"Processing failed: {status.get('processing_error')}"
        assert status['chunks_created'] > 0
        print(f"✓ Document processed: {status['chunks_created']} chunks created")
        
        # Retrieve chunks from database
        async with get_db_session() as session:
            result = await session.execute(
                select(DocumentChunk)
                .where(DocumentChunk.doc_id == doc_id)
                .order_by(DocumentChunk.chunk_index)
            )
            chunks = result.scalars().all()
        
        assert len(chunks) > 0, "No chunks found in database"
        print(f"✓ Retrieved {len(chunks)} chunks from database")
        
        # Verify embeddings
        chunks_with_embeddings = 0
        for chunk in chunks:
            if chunk.embedding and len(chunk.embedding) > 0:
                chunks_with_embeddings += 1
                
                # Verify embedding properties
                embedding_array = np.array(chunk.embedding)
                assert embedding_array.shape == (384,), f"Wrong embedding dimension: {embedding_array.shape}"
                
                # Check if normalized (L2 norm should be ~1.0)
                norm = np.linalg.norm(embedding_array)
                assert 0.99 <= norm <= 1.01, f"Embedding not normalized: {norm}"
        
        assert chunks_with_embeddings == len(chunks), \
            f"Only {chunks_with_embeddings}/{len(chunks)} chunks have embeddings"
        
        print(f"✓ All {chunks_with_embeddings} chunks have valid embeddings (384-dim, normalized)")
        
        # Test semantic similarity
        # Find confidentiality and compensation chunks
        confidentiality_chunk = None
        compensation_chunk = None
        
        for chunk in chunks:
            if 'confidential' in chunk.chunk_text.lower():
                confidentiality_chunk = chunk
            elif 'salary' in chunk.chunk_text.lower():
                compensation_chunk = chunk
        
        if confidentiality_chunk and compensation_chunk:
            emb1 = np.array(confidentiality_chunk.embedding)
            emb2 = np.array(compensation_chunk.embedding)
            
            # Cosine similarity (embeddings are normalized, so dot product = cosine similarity)
            similarity = np.dot(emb1, emb2)
            
            print(f"✓ Semantic similarity test: confidentiality vs salary = {similarity:.4f}")
            assert 0 <= similarity <= 1, f"Invalid similarity score: {similarity}"
        
        print(f"\n{'='*60}")
        print("FULL PIPELINE TEST PASSED!")
        print(f"{'='*60}")
        print(f"  Document ID: {doc_id}")
        print(f"  Chunks: {len(chunks)}")
        print(f"  Embeddings: {chunks_with_embeddings}/{len(chunks)}")
        print(f"  Status: {status['status']}")
        print(f"{'='*60}\n")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(test_full_pipeline_with_embeddings())
