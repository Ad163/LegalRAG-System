"""
Integration test for answer generation with Gemini.
Tests end-to-end RAG pipeline: Upload → Chunk → Embed → Retrieve → Generate.
"""

import asyncio
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db, get_db_session
from src.utils.config import settings
from src.utils.models import Document, DocumentChunk
from sqlalchemy import select


async def cleanup_test_data():
    """Clean up test data from previous runs."""
    print("Cleaning up previous test data...")
    async with get_db_session() as session:
        # Delete all chunks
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


async def test_answer_generation():
    """Test end-to-end answer generation with Gemini."""
    
    await init_db(settings.database_url)
    await cleanup_test_data()
    
    try:
        # Step 1: Upload test document
        print("=== Step 1: Uploading Test Document ===\n")
        
        test_doc = {
            "filename": "employment_agreement.txt",
            "text": """EMPLOYMENT AGREEMENT

This Employment Agreement is made on January 1, 2026, between TechCorp Inc. and John Smith.

1. CONFIDENTIALITY

1.1 Non-Disclosure Obligation
Employee shall not disclose any Confidential Information to third parties without prior written consent. Confidential Information includes trade secrets, client data, source code, and business strategies.

1.2 Protection Measures
Employee agrees to take all reasonable measures to protect the confidentiality of proprietary information, including secure storage and limited access.

1.3 Post-Employment
Confidentiality obligations continue for 2 years after employment termination.

2. COMPENSATION

2.1 Base Salary
Annual base salary of $150,000, payable in monthly installments.

2.2 Stock Options
Employee receives 10,000 stock options vesting over 4 years with a 1-year cliff.

2.3 Benefits
Comprehensive health insurance, dental, vision, and 401(k) matching up to 6%.

3. TERMINATION

3.1 Notice Period
Either party may terminate with 30 days written notice.

3.2 Severance
If terminated without cause, employee receives 3 months severance pay.

3.3 Return of Property
Upon termination, employee must return all company property and delete confidential files.

4. NON-COMPETE

4.1 Restriction Period
Employee shall not work for direct competitors for 12 months after termination.

4.2 Geographic Scope
Non-compete applies within 50 miles of company offices.
""",
            "metadata": {
                "jurisdiction": "US-CA",
                "document_type": "employment_contract",
                "effective_date": "2026-01-01"
            }
        }
        
        ingestion = DocumentIngestion(
            storage_path="data/raw",
            auto_chunk=True,
            auto_embed=True
        )
        
        success, error, doc_id = await ingestion.ingest_document(
            filename=test_doc["filename"],
            file_content=test_doc["text"].encode('utf-8'),
            metadata=test_doc["metadata"]
        )
        
        assert success, f"Upload failed: {error}"
        print(f"Uploaded document: {doc_id}")
        
        # Wait for processing
        print("Waiting for chunking and embedding...")
        await asyncio.sleep(5)
        
        # Verify chunks were created
        async with get_db_session() as session:
            result = await session.execute(select(DocumentChunk))
            chunks = result.scalars().all()
            print(f"Created {len(chunks)} chunks\n")
            assert len(chunks) > 0, "No chunks were created"
        
        # Step 2: Initialize Answer Generator
        print("=== Step 2: Initializing Answer Generator ===\n")
        
        generator = AnswerGenerator(
            llm_provider="gemini",
            llm_model="gemini-2.5-flash",  # Using Flash for higher free tier limits
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            temperature=0.3
        )
        
        await generator.initialize_retrieval()
        print(f"Initialized with model: {generator.llm_client.model_name}\n")
        
        # Step 3: Test Questions
        print("=== Step 3: Testing Question Answering ===\n")
        
        test_questions = [
            "What are the employee's confidentiality obligations?",
            "How much is the base salary and what benefits are included?",
            "What is the notice period for termination?",
            "What are the non-compete restrictions?"
        ]
        
        for i, question in enumerate(test_questions, 1):
            print(f"\n--- Question {i} ---")
            print(f"Q: {question}")
            
            answer = await generator.generate_answer(question)
            
            print(f"\nA: {answer.answer}\n")
            print(f"Confidence: {answer.confidence:.2f}")
            print(f"Model: {answer.model}")
            print(f"Retrieved: {answer.total_chunks_retrieved} chunks")
            print(f"Timing: Retrieval={answer.retrieval_time_ms:.1f}ms, Generation={answer.generation_time_ms:.1f}ms")
            print(f"Tokens: {answer.prompt_tokens} prompt, {answer.completion_tokens} completion")
            
            print(f"\nCitations ({len(answer.citations)}):")
            for j, cit in enumerate(answer.citations[:3], 1):
                print(f"  [{j}] Section {cit.section}: {cit.text[:100]}...")
                print(f"      Score: {cit.score:.3f}")
            
            # Validate answer quality
            assert len(answer.answer) > 20, "Answer too short"
            assert answer.total_chunks_retrieved > 0, "No chunks retrieved"
            assert len(answer.citations) > 0, "No citations provided"
        
        # Step 4: Test with filters
        print("\n\n=== Step 4: Testing with Metadata Filters ===\n")
        
        filtered_answer = await generator.generate_answer(
            question="What compensation is offered?",
            filters={"clause_type": "compensation"}
        )
        
        print(f"Q: What compensation is offered? (filtered by clause_type)")
        print(f"\nA: {filtered_answer.answer}")
        print(f"\nCitations: {len(filtered_answer.citations)}")
        
        # Step 5: Test confidence on ambiguous question
        print("\n\n=== Step 5: Testing Confidence on Out-of-Scope Question ===\n")
        
        oos_answer = await generator.generate_answer(
            "What is the company's revenue?"
        )
        
        print(f"Q: What is the company's revenue?")
        print(f"\nA: {oos_answer.answer}")
        print(f"\nConfidence: {oos_answer.confidence:.2f} (should be low)")
        
        print("\n\n=== All Answer Generation Tests Passed! ===\n")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(test_answer_generation())
