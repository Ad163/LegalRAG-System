"""
Test to demonstrate clickable citation links in answer HTML.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db, get_db_session
from src.utils.config import settings
from src.utils.models import Document, DocumentChunk
from sqlalchemy import select


async def test_clickable_citations():
    """Test HTML generation with clickable citation links."""
    
    await init_db(settings.database_url)
    
    # Check if we have existing data
    async with get_db_session() as session:
        result = await session.execute(select(DocumentChunk))
        chunks = result.scalars().all()
        
        if len(chunks) == 0:
            print("No documents found. Please run test_answer_generation.py first.")
            return
    
    print("=== Testing Clickable Citations ===\n")
    
    # Initialize generator
    generator = AnswerGenerator(
        llm_provider="gemini",
        llm_model="gemini-2.5-flash",
        retrieval_alpha=0.5,
        retrieval_top_k=5,
        temperature=0.3
    )
    
    await generator.initialize_retrieval()
    
    # Test question
    question = "What are the employee's confidentiality obligations?"
    print(f"Question: {question}\n")
    
    answer = await generator.generate_answer(question)
    
    print("=" * 80)
    print("PLAIN TEXT ANSWER:")
    print("=" * 80)
    print(answer.answer)
    print()
    
    print("=" * 80)
    print("HTML ANSWER (with clickable links):")
    print("=" * 80)
    print(answer.answer_html)
    print()
    
    print("=" * 80)
    print("CITATIONS:")
    print("=" * 80)
    for cit in answer.citations:
        print(f"\n[{cit.citation_number}] Document: {cit.source_doc}")
        print(f"    Chunk ID: {cit.chunk_id}")
        print(f"    Section: {cit.section}")
        print(f"    Score: {cit.score:.3f}")
        print(f"    Text: {cit.text[:150]}...")
    print()
    
    print("=" * 80)
    print("FRONTEND USAGE GUIDE:")
    print("=" * 80)
    print("""
The API now returns:
1. 'answer' - Plain text with [Document N] references
2. 'answer_html' - HTML with clickable <a> tags that include:
   - href="#citation-N" for scroll-to-citation functionality
   - class="citation-link" for styling
   - data-chunk, data-source, data-section for interactive features
   - title with preview text on hover

3. 'citations' array with:
   - citation_number: Maps to [Document N] in the text
   - chunk_id: Unique chunk identifier
   - source_doc: Document ID
   - section: Section reference
   - document_url: Link to full document

Frontend Implementation:
- Use 'answer_html' to display the answer with links
- Clicking a citation link can:
  * Scroll to #citation-N in the citations section
  * Open a modal with the full chunk text
  * Navigate to /documents/{source_doc}
  * Highlight the specific section

CSS Example:
  .citation-link {
    color: #0066cc;
    text-decoration: none;
    font-weight: 500;
    padding: 0 2px;
  }
  .citation-link:hover {
    background-color: #f0f8ff;
    border-radius: 3px;
  }

JavaScript Example:
  document.querySelectorAll('.citation-link').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const chunkId = e.target.dataset.chunk;
      const sourceDoc = e.target.dataset.source;
      // Show citation modal or navigate to document
      showCitationModal(chunkId, sourceDoc);
    });
  });
""")
    
    await close_db()


if __name__ == "__main__":
    asyncio.run(test_clickable_citations())
