"""
Human Evaluation Interface for LegalRAG System
Interactive CLI tool for real users to evaluate answer quality.
"""

import asyncio
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.utils.database import init_db, close_db
from src.utils.config import settings


class HumanEvaluator:
    """Interactive evaluation tool for human feedback."""
    
    def __init__(self):
        self.results: List[Dict] = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def print_banner(self):
        """Print welcome banner."""
        print("\n" + "="*80)
        print(" " * 20 + "LEGALRAG HUMAN EVALUATION")
        print("="*80)
        print("\nThis tool allows you to:")
        print("  • Ask legal questions about your documents")
        print("  • Review answers and citations")
        print("  • Rate answer quality (1-5 stars)")
        print("  • Provide feedback on what's good/bad")
        print("  • Results saved for system improvement")
        print("\n" + "="*80 + "\n")
    
    def get_question(self) -> str:
        """Get question from user."""
        print("\n" + "-"*80)
        print("ENTER YOUR QUESTION (or 'quit' to finish, 'examples' for sample questions)")
        print("-"*80)
        question = input("\n❓ Question: ").strip()
        return question
    
    def show_examples(self):
        """Show example questions."""
        examples = [
            "What is the annual license fee in the software license agreement?",
            "What are the hourly rates for different consultant levels?",
            "Compare the governing law clauses across all documents.",
            "What are the confidentiality obligations in the NDA?",
            "How much notice is required to terminate the service agreement?",
            "What happens if the software causes data loss?",
        ]
        
        print("\n" + "="*80)
        print("EXAMPLE QUESTIONS")
        print("="*80)
        for i, ex in enumerate(examples, 1):
            print(f"  {i}. {ex}")
        print("="*80)
    
    def display_answer(self, question: str, answer):
        """Display answer with formatting."""
        print("\n" + "="*80)
        print("ANSWER")
        print("="*80)
        print(f"\n{answer.answer}\n")
        
        print("-"*80)
        print(f"📊 METADATA")
        print("-"*80)
        print(f"  Confidence: {answer.confidence:.2%}")
        print(f"  Model: {answer.model} ({answer.provider})")
        print(f"  Citations: {len(answer.citations)}")
        print(f"  Retrieval Time: {answer.retrieval_time_ms}ms")
        print(f"  Generation Time: {answer.generation_time_ms/1000:.1f}s")
        
        if answer.citations:
            print("\n" + "-"*80)
            print(f"📚 CITATIONS (Top 3)")
            print("-"*80)
            for i, cit in enumerate(answer.citations[:3], 1):
                print(f"\n  [{i}] {cit.source_doc}")
                print(f"      Section: {cit.section}")
                print(f"      Score: {cit.score:.3f}")
                print(f"      Text: {cit.text[:150]}...")
        
        print("\n" + "="*80)
    
    def get_rating(self) -> Dict:
        """Get user rating and feedback."""
        print("\n" + "-"*80)
        print("YOUR EVALUATION")
        print("-"*80)
        
        # Overall rating
        while True:
            try:
                rating = input("\n⭐ Overall Rating (1-5 stars): ").strip()
                rating = int(rating)
                if 1 <= rating <= 5:
                    break
                print("  ❌ Please enter a number between 1 and 5")
            except ValueError:
                print("  ❌ Please enter a valid number")
        
        # Accuracy
        while True:
            accuracy = input("\n✅ Answer Accuracy (correct/partially/incorrect/unknown): ").strip().lower()
            if accuracy in ['correct', 'partially', 'incorrect', 'unknown', 'c', 'p', 'i', 'u']:
                if accuracy == 'c':
                    accuracy = 'correct'
                elif accuracy == 'p':
                    accuracy = 'partially'
                elif accuracy == 'i':
                    accuracy = 'incorrect'
                elif accuracy == 'u':
                    accuracy = 'unknown'
                break
            print("  ❌ Please enter: correct/partially/incorrect/unknown")
        
        # Citation quality
        while True:
            citations = input("\n📚 Citations Quality (good/fair/poor/na): ").strip().lower()
            if citations in ['good', 'fair', 'poor', 'na', 'g', 'f', 'p', 'n']:
                if citations == 'g':
                    citations = 'good'
                elif citations == 'f':
                    citations = 'fair'
                elif citations == 'p':
                    citations = 'poor'
                elif citations == 'n':
                    citations = 'na'
                break
            print("  ❌ Please enter: good/fair/poor/na")
        
        # Free-form feedback
        print("\n💭 Additional Feedback (optional, press Enter to skip):")
        feedback = input("   ").strip()
        
        return {
            "rating": rating,
            "accuracy": accuracy,
            "citations_quality": citations,
            "feedback": feedback if feedback else None
        }
    
    def save_results(self):
        """Save evaluation results to file."""
        output_dir = Path("evaluation_results/human")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"human_eval_{self.session_id}.json"
        filepath = output_dir / filename
        
        data = {
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "total_questions": len(self.results),
            "average_rating": sum(r["evaluation"]["rating"] for r in self.results) / len(self.results) if self.results else 0,
            "results": self.results
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"\n✅ Results saved to: {filepath}")
    
    def print_summary(self):
        """Print session summary."""
        if not self.results:
            print("\n⚠️ No questions evaluated")
            return
        
        print("\n" + "="*80)
        print("SESSION SUMMARY")
        print("="*80)
        
        total = len(self.results)
        avg_rating = sum(r["evaluation"]["rating"] for r in self.results) / total
        avg_confidence = sum(r["answer_data"]["confidence"] for r in self.results) / total
        
        accuracy_counts = {}
        for r in self.results:
            acc = r["evaluation"]["accuracy"]
            accuracy_counts[acc] = accuracy_counts.get(acc, 0) + 1
        
        print(f"\nQuestions Evaluated: {total}")
        print(f"Average Human Rating: {avg_rating:.2f}/5.0 ⭐")
        print(f"Average System Confidence: {avg_confidence:.2%}")
        
        print(f"\nAccuracy Breakdown:")
        for acc, count in accuracy_counts.items():
            print(f"  {acc.capitalize()}: {count}/{total} ({count/total*100:.1f}%)")
        
        # Calculate correlation between confidence and rating
        if total >= 3:
            ratings = [r["evaluation"]["rating"] for r in self.results]
            confidences = [r["answer_data"]["confidence"] for r in self.results]
            
            print(f"\n📊 System Confidence vs Human Rating:")
            for i, (conf, rat) in enumerate(zip(confidences, ratings), 1):
                print(f"  Q{i}: Confidence {conf:.2%} → Rating {rat}/5")
        
        print("="*80)


async def run_evaluation():
    """Main evaluation loop."""
    
    await init_db(settings.database_url)
    
    try:
        evaluator = HumanEvaluator()
        evaluator.print_banner()
        
        # Initialize generator
        print("Initializing answer generator...")
        generator = AnswerGenerator(
            llm_provider="ollama",
            llm_model="llama3.1:8b",
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            enable_reranking=False,
            temperature=0.3
        )
        await generator.initialize_retrieval()
        print(f"✅ Ready! Using {generator.llm_client.model_name}\n")
        
        # Evaluation loop
        while True:
            question = evaluator.get_question()
            
            if question.lower() == 'quit':
                break
            elif question.lower() == 'examples':
                evaluator.show_examples()
                continue
            elif not question:
                print("❌ Please enter a question")
                continue
            
            # Generate answer
            print("\n⏳ Generating answer...")
            try:
                answer = await generator.generate_answer(question)
                
                # Display answer
                evaluator.display_answer(question, answer)
                
                # Get user evaluation
                evaluation = evaluator.get_rating()
                
                # Store result
                evaluator.results.append({
                    "question": question,
                    "answer_data": {
                        "answer": answer.answer,
                        "confidence": answer.confidence,
                        "model": answer.model,
                        "provider": answer.provider,
                        "citations_count": len(answer.citations),
                        "retrieval_time_ms": answer.retrieval_time_ms,
                        "generation_time_ms": answer.generation_time_ms
                    },
                    "evaluation": evaluation,
                    "timestamp": datetime.now().isoformat()
                })
                
                print(f"\n✅ Evaluation saved! ({len(evaluator.results)} questions so far)")
                
            except Exception as e:
                print(f"\n❌ Error generating answer: {e}")
                continue
        
        # Show summary and save
        evaluator.print_summary()
        if evaluator.results:
            evaluator.save_results()
        
    finally:
        await close_db()


if __name__ == "__main__":
    print("\n🚀 Starting Human Evaluation Interface...")
    print("   Make sure you have documents uploaded and indexed.")
    print("   Press Ctrl+C to exit anytime.\n")
    
    try:
        asyncio.run(run_evaluation())
    except KeyboardInterrupt:
        print("\n\n👋 Evaluation interrupted. Goodbye!")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        raise
