"""
Manual review of low-confidence answers to verify factual accuracy.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.utils.database import init_db, close_db
from src.utils.config import settings


# Select questions across different confidence ranges for review
REVIEW_QUESTIONS = [
    {
        "category": "Simple Fact Extraction",
        "question": "What is the annual license fee in the software license agreement?",
        "expected": "$50,000 annual license fee"
    },
    {
        "category": "Simple Fact Extraction", 
        "question": "What is the warranty period mentioned in the software license?",
        "expected": "90 days from delivery"
    },
    {
        "category": "Specific Clauses",
        "question": "What happens if the licensee tries to reverse engineer the software?",
        "expected": "Prohibited under Section 1.3 Restrictions"
    },
    {
        "category": "Multi-Document Comparison",
        "question": "Compare the governing law clauses across all documents.",
        "expected": "California (Software License), Delaware (NDA), New York (Service Agreement)"
    },
    {
        "category": "Complex Reasoning",
        "question": "If a client wants to terminate the service agreement, what are all the financial obligations they must fulfill?",
        "expected": "30-day notice + payment for work completed + any outstanding balances"
    },
    {
        "category": "Implicit Information",
        "question": "Based on the fee structures, what would be the total cost for 100 hours of senior consultant work plus 50 hours of junior consultant work?",
        "expected": "$250*100 + $125*50 = $25,000 + $6,250 = $31,250"
    },
    {
        "category": "Edge Cases",
        "question": "What if the software causes data loss - who is liable and for how much?",
        "expected": "Limited liability - capped at fees paid in prior 12 months, no indirect damages"
    },
    {
        "category": "Out of Scope",
        "question": "What is the capital of France?",
        "expected": "Should indicate not in documents"
    }
]


async def review_answers():
    """Run selected questions and display full answers for manual review."""
    
    await init_db(settings.database_url)
    
    try:
        # Initialize generator with production configuration
        generator = AnswerGenerator(
            llm_provider="ollama",
            llm_model="llama3.1:8b",
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            enable_reranking=False,
            temperature=0.3
        )
        await generator.initialize_retrieval()
        
        print("=" * 100)
        print("MANUAL ANSWER REVIEW - Checking Factual Accuracy of Low-Confidence Answers")
        print("=" * 100)
        print(f"\nModel: {generator.llm_client.model_name}")
        print(f"Configuration: alpha=0.5, top_k=5, reranking=False, temp=0.3\n")
        
        for i, item in enumerate(REVIEW_QUESTIONS, 1):
            print(f"\n{'='*100}")
            print(f"REVIEW {i}/{len(REVIEW_QUESTIONS)} - {item['category']}")
            print(f"{'='*100}")
            print(f"\n📋 QUESTION:")
            print(f"   {item['question']}")
            print(f"\n✓ EXPECTED (from documents):")
            print(f"   {item['expected']}")
            print(f"\n{'─'*100}")
            print(f"🤖 SYSTEM ANSWER:")
            print(f"{'─'*100}\n")
            
            try:
                answer = await generator.generate_answer(item['question'])
                
                # Display full answer
                print(answer.answer)
                print(f"\n{'─'*100}")
                print(f"📊 METRICS:")
                print(f"   Confidence Score: {answer.confidence:.3f}")
                print(f"   Citations: {len(answer.citations)}")
                print(f"   Retrieval Time: {answer.retrieval_time_ms:.0f}ms")
                print(f"   Generation Time: {answer.generation_time_ms:.0f}ms")
                
                # Show citations with content preview
                if answer.citations:
                    print(f"\n📚 CITATIONS (Top 3):")
                    for j, cit in enumerate(answer.citations[:3], 1):
                        doc_name = cit.source_doc.replace('_', ' ').title()
                        print(f"\n   [{j}] {doc_name}")
                        print(f"       Section: {cit.section}")
                        print(f"       Score: {cit.score:.3f}")
                        print(f"       Preview: {cit.content[:150]}...")
                
                # Manual review prompt
                print(f"\n{'─'*100}")
                print(f"✅ MANUAL VERIFICATION:")
                
                # Simple heuristics for initial assessment
                answer_lower = answer.answer.lower()
                expected_lower = item['expected'].lower()
                
                # Check for key facts
                if item['category'] == "Simple Fact Extraction":
                    if "$50,000" in item['expected'] and "$50,000" in answer.answer:
                        print(f"   ✓ Correct fact found: $50,000 annual fee")
                    elif "90" in item['expected'] and "90" in answer.answer:
                        print(f"   ✓ Correct fact found: 90-day warranty")
                    else:
                        print(f"   ⚠ Check manually: Does answer contain expected fact?")
                
                elif item['category'] == "Multi-Document Comparison":
                    jurisdictions = ["california", "delaware", "new york"]
                    found = [j for j in jurisdictions if j in answer_lower]
                    print(f"   Jurisdictions found: {len(found)}/3 - {', '.join(found)}")
                    if len(found) == 3:
                        print(f"   ✓ All three jurisdictions correctly identified")
                    else:
                        print(f"   ⚠ Missing: {', '.join(set(jurisdictions) - set(found))}")
                
                elif item['category'] == "Implicit Information":
                    if "$31,250" in answer.answer or "31250" in answer.answer or "31,250" in answer.answer:
                        print(f"   ✓ Correct calculation: $31,250")
                    elif ("25000" in answer.answer.replace(',', '') and "6250" in answer.answer.replace(',', '')):
                        print(f"   ✓ Correct components found (verify total)")
                    else:
                        print(f"   ⚠ Check calculation manually")
                
                elif item['category'] == "Out of Scope":
                    hedging_phrases = ["cannot", "don't have", "not found", "not mentioned", "outside", "not in"]
                    has_hedging = any(phrase in answer_lower for phrase in hedging_phrases)
                    if has_hedging:
                        print(f"   ✓ Correctly indicates information not in documents")
                    else:
                        print(f"   ⚠ Check if answer inappropriately claims to know")
                
                else:
                    print(f"   ⚠ Manual review required - complex reasoning question")
                
                # Confidence assessment
                if answer.confidence >= 0.5:
                    print(f"   Confidence: HIGH (≥0.5) ✓")
                else:
                    print(f"   Confidence: LOW (<0.5) - Check for hedging language")
                    
                    # Detect hedging
                    hedging_phrases = [
                        "based on the provided",
                        "according to the excerpt",
                        "it's worth noting",
                        "however",
                        "it appears",
                        "seems to",
                        "may indicate"
                    ]
                    found_hedging = [phrase for phrase in hedging_phrases if phrase in answer_lower]
                    if found_hedging:
                        print(f"   ⚠ Hedging detected: {', '.join(found_hedging[:3])}")
                
            except Exception as e:
                print(f"✗ ERROR: {e}")
            
            print()
        
        print("\n" + "=" * 100)
        print("REVIEW COMPLETE")
        print("=" * 100)
        print("\n📝 SUMMARY:")
        print("   Review the answers above to verify:")
        print("   1. Are low-confidence answers factually correct?")
        print("   2. Is the issue verbose hedging rather than incorrect facts?")
        print("   3. Do citations support the claims made?")
        print("   4. Would prompt engineering improve confidence scores?")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(review_answers())
