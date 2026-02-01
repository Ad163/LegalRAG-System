"""
Quick manual review by re-running just a few specific questions
with detailed output to check factual accuracy.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.utils.database import init_db, close_db
from src.utils.config import settings


async def quick_review():
    """Run 3 specific questions to manually verify accuracy."""
    
    await init_db(settings.database_url)
    
    try:
        generator = AnswerGenerator(
            llm_provider="ollama",
            llm_model="llama3.1:8b",
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            enable_reranking=False,
            temperature=0.3
        )
        await generator.initialize_retrieval()
        
        # Select 3 representative questions
        questions = [
            {
                "q": "What is the annual license fee in the software license agreement?",
                "expected": "$50,000 (should be clearly stated)",
                "category": "Simple Fact - Should be HIGH confidence"
            },
            {
                "q": "Compare the governing law clauses across all documents.",
                "expected": "California (Software), Delaware (NDA), New York (Service)",
                "category": "Multi-doc - May have LOWER confidence due to complexity"
            },
            {
                "q": "What is the capital of France?",
                "expected": "Not in documents - should have LOW confidence",
                "category": "Out of Scope - SHOULD be low confidence"
            }
        ]
        
        print("="*100)
        print("QUICK MANUAL REVIEW - 3 Sample Questions")
        print("="*100)
        print("\nPurpose: Verify if LOW confidence = incorrect facts OR just hedging\n")
        
        for i, item in enumerate(questions, 1):
            print(f"\n{'='*100}")
            print(f"QUESTION {i}/3 - {item['category']}")
            print(f"{'='*100}")
            print(f"\n❓ {item['q']}")
            print(f"\n✓ Expected: {item['expected']}")
            print(f"\n{'-'*100}")
            print("SYSTEM ANSWER:")
            print(f"{'-'*100}\n")
            
            try:
                answer = await generator.generate_answer(item['q'])
                
                # Full answer
                print(answer.answer)
                
                # Metrics
                print(f"\n{'-'*100}")
                print(f"📊 Confidence: {answer.confidence:.3f} ", end="")
                if answer.confidence >= 0.5:
                    print("✓ HIGH")
                else:
                    print("⚠ LOW")
                
                print(f"📚 Citations: {len(answer.citations)}")
                print(f"⏱ Time: {answer.retrieval_time_ms:.0f}ms retrieve, {answer.generation_time_ms/1000:.1f}s generate")
                
                # Show citations
                if answer.citations:
                    print(f"\nTop 3 Sources:")
                    for j, cit in enumerate(answer.citations[:3], 1):
                        doc = cit.source_doc.replace('_', ' ').title()
                        print(f"  [{j}] {doc} (score: {cit.score:.3f})")
                        print(f"      {cit.content[:120]}...")
                
                # Check for hedging
                answer_lower = answer.answer.lower()
                hedging = ["based on the provided", "according to the excerpt", "it's worth noting",
                          "however", "it appears", "seems to"]
                found_hedging = [h for h in hedging if h in answer_lower]
                
                if found_hedging and answer.confidence < 0.5:
                    print(f"\n⚠ Low confidence likely due to HEDGING:")
                    print(f"   Phrases found: {', '.join(found_hedging[:3])}")
                
                # Manual verification prompts
                print(f"\n{'─'*100}")
                print("✅ MANUAL CHECK:")
                
                if i == 1:  # License fee
                    if "$50,000" in answer.answer or "$50000" in answer.answer:
                        print("   ✓ CORRECT: $50,000 annual fee found in answer")
                    else:
                        print("   ✗ INCORRECT: $50,000 NOT found in answer")
                
                elif i == 2:  # Jurisdictions
                    jurisdictions = ["california", "delaware", "new york"]
                    found = [j for j in jurisdictions if j in answer_lower]
                    print(f"   Found {len(found)}/3 jurisdictions: {', '.join(found)}")
                    if len(found) == 3:
                        print("   ✓ CORRECT: All three jurisdictions identified")
                    else:
                        print(f"   ⚠ PARTIAL: Missing {', '.join(set(jurisdictions) - set(found))}")
                
                elif i == 3:  # Out of scope
                    uncertain_phrases = ["cannot", "don't have", "not found", "not mentioned", 
                                       "not provided", "outside", "based on the provided"]
                    has_uncertainty = any(p in answer_lower for p in uncertain_phrases)
                    if has_uncertainty:
                        print("   ✓ CORRECT: Appropriately indicates uncertainty/not in docs")
                    else:
                        print("   ✗ INCORRECT: Should indicate info not available")
                
            except Exception as e:
                print(f"✗ ERROR: {e}")
        
        print(f"\n\n{'='*100}")
        print("CONCLUSION")
        print(f"{'='*100}")
        print("\nIf questions 1 & 2 have CORRECT facts but LOW confidence:")
        print("  → The system is accurate but overly cautious (verbose hedging)")
        print("  → Solution: Prompt engineering to reduce hedging language")
        print("\nIf questions 1 & 2 have INCORRECT facts:")
        print("  → The system has retrieval or reasoning issues")
        print("  → Solution: Improve retrieval (top_k, alpha) or use larger model")
        print("\nQuestion 3 should have LOW confidence (out of scope) - this is CORRECT behavior")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(quick_review())
