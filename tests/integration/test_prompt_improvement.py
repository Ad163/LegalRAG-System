"""
Quick A/B test: Compare old vs new prompt performance on 5 questions.
Tests if new direct prompt improves confidence without losing accuracy.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.utils.database import init_db, close_db
from src.utils.config import settings


# 5 test questions covering different difficulty levels
TEST_QUESTIONS = [
    {
        "q": "What is the annual license fee in the software license agreement?",
        "expected": "$50,000",
        "type": "Simple Fact"
    },
    {
        "q": "What is the warranty period?",
        "expected": "90 days",
        "type": "Simple Fact"
    },
    {
        "q": "What are the hourly rates for consultants?",
        "expected": "Senior $250, Mid $175, Junior $125",
        "type": "Multi-part Fact"
    },
    {
        "q": "Compare the governing law clauses across all documents.",
        "expected": "California, Delaware, New York",
        "type": "Multi-Document"
    },
    {
        "q": "What is the capital of France?",
        "expected": "Not in documents",
        "type": "Out of Scope"
    }
]


async def test_new_prompt():
    """Test new direct prompt style."""
    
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
        
        print("="*100)
        print("PROMPT ENGINEERING TEST - New Direct Prompt")
        print("="*100)
        print("\nGoal: Reduce hedging, increase confidence while maintaining accuracy")
        print(f"Model: {generator.llm_client.model_name}\n")
        
        results = []
        total_confidence = 0
        high_confidence_count = 0
        
        for i, item in enumerate(TEST_QUESTIONS, 1):
            print(f"\n{'─'*100}")
            print(f"QUESTION {i}/5 - {item['type']}")
            print(f"{'─'*100}")
            print(f"\n❓ {item['q']}")
            print(f"✓ Expected: {item['expected']}")
            
            try:
                answer = await generator.generate_answer(item['q'])
                
                # Show answer
                print(f"\n💬 ANSWER:")
                print(f"{answer.answer}")
                
                # Metrics
                print(f"\n📊 METRICS:")
                print(f"   Confidence: {answer.confidence:.3f} ", end="")
                if answer.confidence >= 0.5:
                    print("✅ HIGH")
                    high_confidence_count += 1
                else:
                    print("⚠️  LOW")
                
                print(f"   Citations: {len(answer.citations)}")
                print(f"   Time: {answer.generation_time_ms/1000:.1f}s")
                
                # Check for hedging reduction
                answer_lower = answer.answer.lower()
                old_hedging = ["based on the provided", "according to the excerpt", 
                              "it's worth noting", "it should be noted"]
                found_old = [h for h in old_hedging if h in answer_lower]
                
                if found_old:
                    print(f"   ⚠️  Old hedging still present: {', '.join(found_old)}")
                else:
                    print(f"   ✅ No old-style hedging detected")
                
                # Quick fact check
                expected_lower = item['expected'].lower()
                if item['type'] == "Simple Fact":
                    if "$50,000" in item['expected'] and "$50,000" in answer.answer:
                        print(f"   ✅ Fact verified: $50,000 found")
                    elif "90" in item['expected'] and "90" in answer.answer:
                        print(f"   ✅ Fact verified: 90 days found")
                    elif "$250" in item['expected'] and "$250" in answer.answer:
                        print(f"   ✅ Fact verified: Rates found")
                
                elif item['type'] == "Multi-Document":
                    jurisdictions = ["california", "delaware", "new york"]
                    found_jurisdictions = [j for j in jurisdictions if j in answer_lower]
                    print(f"   Jurisdictions: {len(found_jurisdictions)}/3 found")
                
                elif item['type'] == "Out of Scope":
                    if "not in" in answer_lower or "not found" in answer_lower:
                        print(f"   ✅ Correctly indicates not in documents")
                
                results.append({
                    "question": item['q'],
                    "type": item['type'],
                    "confidence": answer.confidence,
                    "answer_length": len(answer.answer)
                })
                
                total_confidence += answer.confidence
                
            except Exception as e:
                print(f"\n✗ ERROR: {e}")
                results.append({"question": item['q'], "error": str(e)})
        
        # Summary
        print(f"\n\n{'='*100}")
        print("SUMMARY - NEW PROMPT PERFORMANCE")
        print(f"{'='*100}")
        print(f"\nQuestions Tested: {len(TEST_QUESTIONS)}")
        print(f"High Confidence (≥0.5): {high_confidence_count}/{len(TEST_QUESTIONS)} ({high_confidence_count/len(TEST_QUESTIONS)*100:.0f}%)")
        print(f"Average Confidence: {total_confidence/len(TEST_QUESTIONS):.3f}")
        
        print(f"\nBreakdown by Type:")
        by_type = {}
        for r in results:
            if 'error' not in r:
                t = r['type']
                if t not in by_type:
                    by_type[t] = []
                by_type[t].append(r['confidence'])
        
        for t, confs in by_type.items():
            avg = sum(confs) / len(confs)
            print(f"  {t}: {avg:.3f} avg ({len(confs)} questions)")
        
        print(f"\n{'─'*100}")
        print("COMPARISON TO OLD PROMPT (from previous evaluation):")
        print(f"{'─'*100}")
        print("Old Prompt:")
        print("  - Simple Facts: 0.46 avg confidence")
        print("  - Multi-Document: 0.49 avg confidence")
        print("  - Overall Success: 29% (6/21)")
        print("\nExpected Improvement:")
        print("  - Simple Facts: Should be >0.50 (clearer facts)")
        print("  - Overall: Target 40-50% high confidence")
        print("  - Style: Less hedging, more direct statements")
        
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(test_new_prompt())
