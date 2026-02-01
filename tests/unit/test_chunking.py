"""
Test chunking engine with sample documents.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.chunking.chunker import LegalChunker, DocumentType, DocumentTypeDetector


def test_document_type_detection():
    """Test document type detection."""
    print("\n=== Testing Document Type Detection ===\n")
    
    # Test contract detection
    contract_text = """
    EMPLOYMENT AGREEMENT
    
    This Employment Agreement is entered into between Company and Employee.
    
    WHEREAS, the parties hereby agree to the following terms...
    
    1. EMPLOYMENT
    1.1 Position. Employee shall serve as...
    """
    
    doc_type = DocumentTypeDetector.detect_type(contract_text)
    print(f"Contract text detected as: {doc_type.value}")
    assert doc_type == DocumentType.CONTRACT, "Failed to detect contract"
    
    # Test case detection
    case_text = """
    SUPREME COURT OF CALIFORNIA
    
    Plaintiff v. Defendant
    
    OPINION BY Justice Smith
    
    The appellant argues...
    
    HOLDING: We affirm the lower court's decision.
    """
    
    doc_type = DocumentTypeDetector.detect_type(case_text)
    print(f"Case text detected as: {doc_type.value}")
    assert doc_type == DocumentType.CASE, "Failed to detect case"
    
    # Test statute detection
    statute_text = """
    CALIFORNIA CIVIL CODE
    
    TITLE 1. GENERAL PROVISIONS
    
    § 1550. Essential Elements of Contract
    
    It is essential to the existence of a contract that there should be:
    (a) Parties capable of contracting;
    (b) Their consent;
    """
    
    doc_type = DocumentTypeDetector.detect_type(statute_text)
    print(f"Statute text detected as: {doc_type.value}")
    assert doc_type == DocumentType.STATUTE, "Failed to detect statute"
    
    print("✅ All document type tests passed!\n")


def test_contract_chunking():
    """Test contract chunking."""
    print("\n=== Testing Contract Chunking ===\n")
    
    # Read sample contract
    contract_path = Path(__file__).parent.parent / "data" / "sample" / "employment_contract.txt"
    
    if not contract_path.exists():
        print(f"⚠️  Sample contract not found at {contract_path}")
        print("Creating a sample contract for testing...")
        
        sample_contract = """EMPLOYMENT AGREEMENT

This Employment Agreement ("Agreement") is entered into as of January 1, 2024, between TechCorp Inc. ("Employer") and John Doe ("Employee").

WHEREAS, Employer desires to employ Employee, and Employee desires to be employed by Employer, on the terms and conditions set forth herein.

NOW, THEREFORE, in consideration of the mutual covenants and agreements contained herein, the parties agree as follows:

1. EMPLOYMENT

1.1 Position. Employer hereby employs Employee as a Senior Software Engineer, and Employee accepts such employment, subject to the terms and conditions of this Agreement.

1.2 Duties. Employee shall perform such duties and responsibilities as are customarily associated with the position and such other duties as may be assigned by Employer from time to time.

1.3 Reporting. Employee shall report to the Chief Technology Officer or such other person as Employer may designate.

2. TERM AND TERMINATION

2.1 Term. The initial term of this Agreement shall be for a period of two (2) years commencing on January 1, 2024, unless earlier terminated as provided herein.

2.2 Termination for Cause. Employer may terminate Employee's employment for Cause upon written notice to Employee. "Cause" shall mean: (a) Employee's willful misconduct or gross negligence; (b) Employee's conviction of a felony; or (c) Employee's material breach of this Agreement.

2.3 Termination without Cause. Either party may terminate this Agreement without Cause upon thirty (30) days' prior written notice to the other party.

3. COMPENSATION AND BENEFITS

3.1 Base Salary. Employer shall pay Employee an annual base salary of $150,000, payable in accordance with Employer's regular payroll practices.

3.2 Benefits. Employee shall be entitled to participate in all employee benefit plans maintained by Employer for its employees, subject to the terms of such plans.

3.3 Vacation. Employee shall be entitled to twenty (20) days of paid vacation per year, accrued in accordance with Employer's policies.

4. CONFIDENTIALITY

4.1 Confidential Information. Employee acknowledges that during employment, Employee will have access to Confidential Information of Employer.

4.2 Non-Disclosure. Employee agrees not to disclose any Confidential Information to any third party without Employer's prior written consent.

4.3 Return of Materials. Upon termination, Employee shall return all materials containing Confidential Information to Employer.

5. NON-COMPETE

5.1 Non-Competition. During employment and for a period of one (1) year thereafter, Employee shall not engage in any business that competes with Employer within a fifty (50) mile radius of Employer's principal place of business.

6. GENERAL PROVISIONS

6.1 Entire Agreement. This Agreement constitutes the entire agreement between the parties and supersedes all prior agreements and understandings.

6.2 Amendments. This Agreement may not be amended except by a written instrument signed by both parties.

6.3 Governing Law. This Agreement shall be governed by the laws of the State of California.

6.4 Severability. If any provision of this Agreement is held to be invalid or unenforceable, the remaining provisions shall continue in full force and effect.

IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.

EMPLOYER:                          EMPLOYEE:
TechCorp Inc.                     John Doe

By: _________________             _________________
Name: Jane Smith                  John Doe
Title: CEO
Date: January 1, 2024            Date: January 1, 2024"""
        
        contract_path.parent.mkdir(parents=True, exist_ok=True)
        contract_path.write_text(sample_contract, encoding='utf-8')
        print(f"✅ Created sample contract at {contract_path}\n")
    
    contract_text = contract_path.read_text(encoding='utf-8')
    
    # Initialize chunker
    chunker = LegalChunker(min_chunk_size=50, max_chunk_size=512)
    
    # Chunk the contract
    chunks = chunker.chunk_document(contract_text, metadata={'doc_id': 'test_contract_001'})
    
    print(f"Total chunks created: {len(chunks)}\n")
    
    # Display first few chunks
    for i, chunk in enumerate(chunks[:5], 1):
        print(f"--- Chunk {i} ---")
        print(f"Type: {chunk.chunk_type}")
        print(f"Section: {chunk.section}")
        print(f"Section Title: {chunk.section_title}")
        print(f"Parent: {chunk.parent_section}")
        print(f"Text (first 100 chars): {chunk.text[:100]}...")
        print(f"Text length: {len(chunk.text)}")
        print()
    
    if len(chunks) > 5:
        print(f"... and {len(chunks) - 5} more chunks\n")
    
    # Validate chunks
    assert len(chunks) > 0, "No chunks created"
    assert all(chunk.text.strip() for chunk in chunks), "Empty chunks found"
    assert all(chunk.section for chunk in chunks), "Chunks missing section numbers"
    
    print("✅ Contract chunking tests passed!\n")
    
    return chunks


def analyze_chunks(chunks):
    """Analyze chunk statistics."""
    print("\n=== Chunk Analysis ===\n")
    
    chunk_types = {}
    section_counts = {}
    
    for chunk in chunks:
        chunk_types[chunk.chunk_type] = chunk_types.get(chunk.chunk_type, 0) + 1
        
        # Get top-level section
        if chunk.section:
            top_level = chunk.section.split('.')[0]
            section_counts[top_level] = section_counts.get(top_level, 0) + 1
    
    print("Chunk Types:")
    for chunk_type, count in sorted(chunk_types.items()):
        print(f"  {chunk_type}: {count}")
    
    print("\nTop-Level Sections:")
    for section, count in sorted(section_counts.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 0):
        print(f"  Section {section}: {count} chunks")
    
    print(f"\nAverage chunk size: {sum(len(c.text) for c in chunks) / len(chunks):.1f} characters")
    print(f"Min chunk size: {min(len(c.text) for c in chunks)}")
    print(f"Max chunk size: {max(len(c.text) for c in chunks)}")


if __name__ == "__main__":
    print("=" * 60)
    print("LEGAL CHUNKING ENGINE TEST")
    print("=" * 60)
    
    try:
        # Test document type detection
        test_document_type_detection()
        
        # Test contract chunking
        chunks = test_contract_chunking()
        
        # Analyze results
        analyze_chunks(chunks)
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
