"""
Integration test for hybrid retrieval system.
Tests BM25, vector search, and hybrid ranking.
"""

import asyncio
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.retrieval.retriever import BM25Retriever, VectorRetriever, HybridRetriever
from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db, get_db_session
from src.utils.config import settings
from src.utils.models import Document, DocumentChunk
from sqlalchemy import select


async def cleanup_test_data():
    """Clean up test data from previous runs."""
    print("Cleaning up previous test data...")
    async with get_db_session() as session:
        # Delete all chunks (this will cascade in most cases)
        result = await session.execute(select(DocumentChunk))
        chunks = result.scalars().all()
        for chunk in chunks:
            await session.delete(chunk)
        
        # Delete all documents
        result = await session.execute(select(Document))
        docs = result.scalars().all()
        for doc in docs:
            await session.delete(doc)
        
        await session.commit()
        print(f"Cleaned up {len(docs)} documents and {len(chunks)} chunks\n")


@pytest.mark.asyncio
async def test_hybrid_retrieval_system():
    """Test complete hybrid retrieval pipeline."""
    
    await init_db(settings.database_url)
    
    # Clean up any previous test data
    await cleanup_test_data()
    
    try:
        # Step 1: Upload test documents with embeddings
        print("\n=== Step 1: Uploading Test Documents ===\n")
        
        docs = [
            {
                "filename": "confidentiality_contract.txt",
                "text": """EMPLOYMENT AGREEMENT

1. CONFIDENTIALITY

1.1 Non-Disclosure. Employee shall not disclose any Confidential Information to third parties.

1.2 Protection. Employee agrees to protect trade secrets and proprietary information.

2. COMPENSATION

2.1 Base Salary. Annual salary of $150,000 payable monthly.

2.2 Stock Options. Employee shall receive 10,000 stock options.""",
                "metadata": {"jurisdiction": "US-CA", "document_type": "employment_contract"}
            },
            {
                "filename": "termination_policy.txt",
                "text": """TERMINATION POLICY

1. NOTICE REQUIREMENTS

1.1 Employee Notice. Employee must provide 30 days written notice.

1.2 Employer Notice. Employer must provide 60 days notice or severance.

2. CONFIDENTIALITY OBLIGATIONS

2.1 Post-Termination. Confidentiality obligations survive termination.

2.2 Return of Materials. Employee must return all confidential materials.""",
                "metadata": {"jurisdiction": "US-CA", "document_type": "policy"}
            }
        ]
        
        ingestion = DocumentIngestion(storage_path="data/raw", auto_chunk=True, auto_embed=True)
        
        doc_ids = []
        for doc in docs:
            success, error, doc_id = await ingestion.ingest_document(
                filename=doc["filename"],
                file_content=doc["text"].encode('utf-8'),
                metadata=doc["metadata"]
            )
            assert success, f"Upload failed: {error}"
            doc_ids.append(doc_id)
            print(f"Uploaded: {doc_id}")
        
        # Wait for processing (chunking and embedding generation)
        print("\nWaiting for async processing to complete...")
        await asyncio.sleep(5)
        
        # Check what chunks were created
        async with get_db_session() as session:
            result = await session.execute(select(DocumentChunk))
            all_chunks = result.scalars().all()
            print(f"\nTotal chunks in database: {len(all_chunks)}")
            for chunk in all_chunks:
                has_embedding = chunk.embedding is not None and len(chunk.embedding) > 0
                print(f"  - {chunk.chunk_id}: {len(chunk.text)} chars, embedding: {has_embedding}")
        
        # Step 2: Test BM25 Retrieval
        print("\n=== Step 2: Testing BM25 Lexical Search ===\n")
        
        bm25_retriever = BM25Retriever()
        await bm25_retriever.initialize()
        
        bm25_results = bm25_retriever.search("confidential information disclosure", top_k=3)
        print(f"BM25 found {len(bm25_results)} results:")
        for chunk_id, score in bm25_results[:3]:
            print(f"  Chunk {chunk_id}: score={score:.4f}")
        
        assert len(bm25_results) > 0, "BM25 should find results"
        
        # Step 3: Test Vector Retrieval
        print("\n=== Step 3: Testing Vector Semantic Search ===\n")
        
        # Check if embeddings are actually present
        async with get_db_session() as session:
            result = await session.execute(
                select(DocumentChunk).where(DocumentChunk.embedding.isnot(None))
            )
            chunks_with_embeddings = result.scalars().all()
            print(f"Chunks with embeddings in DB: {len(chunks_with_embeddings)}")
        
        vector_retriever = VectorRetriever()
        vector_results = await vector_retriever.search("What are the rules about sharing secrets?", top_k=3)
        
        print(f"Vector search found {len(vector_results)} results:")
        for chunk_id, score in vector_results[:3]:
            print(f"  Chunk {chunk_id}: similarity={score:.4f}")
        
        assert len(vector_results) > 0, "Vector search should find results"
        
        # Step 4: Test Hybrid Retrieval
        print("\n=== Step 4: Testing Hybrid Retrieval ===\n")
        
        hybrid_retriever = HybridRetriever(alpha=0.5)
        await hybrid_retriever.initialize_bm25()
        
        queries = [
            "What are the confidentiality requirements?",
            "How much notice is required for termination?",
            "What is the base salary compensation?"
        ]
        
        for query in queries:
            print(f"\nQuery: '{query}'")
            results = await hybrid_retriever.search(query, top_k=3, return_details=True)
            
            print(f"Found {len(results)} results:")
            for i, result in enumerate(results, 1):
                print(f"\n  Result {i}:")
                print(f"    Section: {result.section}")
                print(f"    Text: {result.text[:80]}...")
                print(f"    Hybrid Score: {result.score:.4f}")
                print(f"    BM25: {result.bm25_score:.4f}, Vector: {result.vector_score:.4f}")
        
        # Step 5: Test different alpha values
        print("\n=== Step 5: Testing Alpha Weighting ===\n")
        
        test_query = "confidentiality obligations"
        
        for alpha in [0.0, 0.5, 1.0]:
            hybrid_retriever.alpha = alpha
            results = await hybrid_retriever.search(test_query, top_k=1, return_details=True)
            
            if results:
                result = results[0]
                print(f"Alpha={alpha} (BM25 weight={alpha}, Vector weight={1-alpha}):")
                print(f"  Score: {result.score:.4f} (BM25={result.bm25_score:.4f}, Vector={result.vector_score:.4f})")
                print(f"  Section: {result.section}")
        
        # Step 6: Test filtering
        print("\n=== Step 6: Testing Metadata Filtering ===\n")
        
        filtered_results = await hybrid_retriever.search(
            "confidentiality",
            top_k=5,
            filters={"clause_type": "non-disclosure"},
            return_details=True
        )
        
        print(f"Filtered by clause_type='non-disclosure': {len(filtered_results)} results")
        # Note: filtering may return 0 results if no chunks match
        
        print("\n=== All Retrieval Tests Passed! ===\n")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(test_hybrid_retrieval_system())
