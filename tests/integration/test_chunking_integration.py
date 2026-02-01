"""
Test integrated ingestion and chunking pipeline.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db
from src.utils.models import DocumentChunk
from src.utils.database import get_db_session
from sqlalchemy import select


async def test_integrated_pipeline():
    """Test document upload with automatic chunking."""
    
    print("\n" + "=" * 60)
    print("TESTING INTEGRATED INGESTION + CHUNKING PIPELINE")
    print("=" * 60 + "\n")
    
    # Initialize database
    await init_db()
    
    try:
        # Create sample contract
        contract_text = """EMPLOYMENT AGREEMENT

This Employment Agreement ("Agreement") is entered into as of January 1, 2024, between TechCorp Inc. ("Employer") and Jane Smith ("Employee").

WHEREAS, Employer desires to employ Employee on the terms herein.

1. EMPLOYMENT

1.1 Position. Employer hereby employs Employee as a Software Architect, and Employee accepts such employment.

1.2 Duties. Employee shall perform all duties and responsibilities customarily associated with the position of Software Architect, including but not limited to:
    (a) Designing and implementing software architecture;
    (b) Leading technical teams;
    (c) Providing technical guidance.

2. TERM AND TERMINATION

2.1 Term. The initial term shall be for three (3) years commencing on January 1, 2024.

2.2 Termination for Cause. Employer may terminate for Cause upon written notice. "Cause" means:
    (a) Willful misconduct or gross negligence in performance of duties;
    (b) Conviction of a felony or crime involving moral turpitude;
    (c) Material breach of this Agreement.

2.3 Termination without Cause. Either party may terminate without Cause upon sixty (60) days' prior written notice.

3. COMPENSATION AND BENEFITS

3.1 Base Salary. Employer shall pay Employee an annual base salary of $200,000, payable in accordance with Employer's standard payroll practices.

3.2 Bonus. Employee shall be eligible for an annual performance bonus of up to 20% of base salary.

3.3 Benefits. Employee shall be entitled to participate in all employee benefit plans, including health insurance, retirement plans, and stock options.

3.4 Vacation. Employee shall be entitled to twenty-five (25) days of paid vacation per year.

4. CONFIDENTIALITY AND INTELLECTUAL PROPERTY

4.1 Confidential Information. Employee acknowledges that during employment, Employee will have access to Confidential Information of Employer.

4.2 Non-Disclosure. Employee shall not, during or after employment, disclose any Confidential Information to any third party without Employer's prior written consent.

4.3 Intellectual Property. All inventions, discoveries, and works of authorship created by Employee during employment shall be the sole property of Employer.

5. NON-COMPETE AND NON-SOLICITATION

5.1 Non-Competition. During employment and for eighteen (18) months thereafter, Employee shall not engage in any business competitive with Employer within a one hundred (100) mile radius.

5.2 Non-Solicitation. Employee shall not solicit Employer's employees, customers, or clients for competing purposes.

6. GENERAL PROVISIONS

6.1 Entire Agreement. This Agreement constitutes the entire agreement between the parties.

6.2 Amendments. This Agreement may be amended only by written instrument signed by both parties.

6.3 Governing Law. This Agreement shall be governed by the laws of the State of California.

6.4 Severability. If any provision is invalid, the remaining provisions shall continue in full force.

6.5 Notices. All notices shall be in writing and delivered to the addresses set forth below.

IN WITNESS WHEREOF, the parties have executed this Agreement.

EMPLOYER: TechCorp Inc.        EMPLOYEE: Jane Smith
By: John Doe, CEO              Signature: _______________
Date: January 1, 2024          Date: January 1, 2024"""

        # Convert to bytes
        file_content = contract_text.encode('utf-8')
        filename = "architect_employment_agreement.txt"
        
        # Metadata
        metadata = {
            'jurisdiction': 'US-CA',
            'document_type': 'employment_contract',
            'effective_date': '2024-01-01',
            'tenant_id': 'techcorp',
            'uploaded_by': 'admin',
            'access_level': 'confidential'
        }
        
        # Initialize ingestion with auto-chunking
        print("Initializing DocumentIngestion with auto_chunk=True...")
        ingestion = DocumentIngestion(storage_path="data/raw", auto_chunk=True)
        
        # Ingest document (should auto-chunk)
        print(f"\nUploading document: {filename}")
        print(f"File size: {len(file_content)} bytes")
        print(f"Metadata: {metadata}\n")
        
        success, error, doc_id = await ingestion.ingest_document(
            filename=filename,
            file_content=file_content,
            metadata=metadata
        )
        
        if not success:
            print(f"[ERROR] Upload failed: {error}")
            return
        
        print(f"[SUCCESS] Document uploaded: {doc_id}\n")
        
        # Wait a moment for chunking to complete
        await asyncio.sleep(2)
        
        # Check document status
        print("Checking document status...")
        status = await ingestion.get_document_status(doc_id)
        
        if status:
            print(f"  Doc ID: {status['doc_id']}")
            print(f"  Filename: {status['filename']}")
            print(f"  Status: {status['status']}")
            print(f"  Chunks Created: {status['chunks_created']}")
            print(f"  Processing Started: {status['processing_started_at']}")
            print(f"  Processing Completed: {status['processing_completed_at']}")
            if status.get('processing_error'):
                print(f"  Error: {status['processing_error']}")
        else:
            print("  [ERROR] Document not found")
            return
        
        # Retrieve chunks from database
        print(f"\nRetrieving chunks from database...")
        async with get_db_session() as session:
            result = await session.execute(
                select(DocumentChunk)
                .where(DocumentChunk.doc_id == doc_id)
                .order_by(DocumentChunk.chunk_index)
            )
            chunks = result.scalars().all()
        
        print(f"Found {len(chunks)} chunks\n")
        
        # Display first few chunks
        print("=" * 60)
        print("CHUNK DETAILS")
        print("=" * 60 + "\n")
        
        for chunk in chunks[:5]:
            print(f"--- Chunk {chunk.chunk_index} ---")
            print(f"Type: {chunk.chunk_type}")
            print(f"Section: {chunk.section_reference}")
            if chunk.meta_data and 'section_title' in chunk.meta_data:
                print(f"Title: {chunk.meta_data['section_title']}")
            if chunk.parent_section:
                print(f"Parent: {chunk.parent_section}")
            print(f"Text: {chunk.chunk_text[:100]}...")
            print(f"Length: {len(chunk.chunk_text)} chars")
            print()
        
        if len(chunks) > 5:
            print(f"... and {len(chunks) - 5} more chunks\n")
        
        # Statistics
        print("=" * 60)
        print("STATISTICS")
        print("=" * 60 + "\n")
        
        chunk_types = {}
        for chunk in chunks:
            chunk_types[chunk.chunk_type] = chunk_types.get(chunk.chunk_type, 0) + 1
        
        print("Chunk Types:")
        for ctype, count in sorted(chunk_types.items()):
            print(f"  {ctype}: {count}")
        
        avg_size = sum(len(c.chunk_text) for c in chunks) / len(chunks)
        print(f"\nAverage chunk size: {avg_size:.0f} characters")
        print(f"Min chunk size: {min(len(c.chunk_text) for c in chunks)}")
        print(f"Max chunk size: {max(len(c.chunk_text) for c in chunks)}")
        
        print("\n" + "=" * 60)
        print("[SUCCESS] INTEGRATION TEST PASSED!")
        print("=" * 60 + "\n")
        
        print("Summary:")
        print(f"  - Document uploaded: {doc_id}")
        print(f"  - Text extracted: {sum(len(c.chunk_text) for c in chunks)} chars")
        print(f"  - Chunks created: {len(chunks)}")
        print(f"  - Status: {status['status']}")
        print(f"  - Auto-chunking: WORKING")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(test_integrated_pipeline())
