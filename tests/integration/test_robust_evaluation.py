"""
Comprehensive RAG system evaluation with real legal documents.
Downloads sample contracts and tests with challenging questions.
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime
import sys
import time
import re

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.generation.answer_generator import AnswerGenerator
from src.ingestion.ingestion import DocumentIngestion
from src.utils.database import init_db, close_db, get_db_session
from src.utils.config import settings
from src.utils.models import Document, DocumentChunk
from src.evaluation.results_logger import (
    ResultsLogger, EvaluationRun, EvaluationConfig, QuestionResult
)
from sqlalchemy import select
from datetime import datetime

# RETRY CONFIGURATION - Set to False for production to fail fast
ENABLE_RETRY = True
MAX_RETRIES = 3
DEFAULT_RETRY_DELAY = 60  # seconds


# Sample legal documents to test with
SAMPLE_DOCUMENTS = [
    {
        "filename": "software_license_agreement.txt",
        "content": """SOFTWARE LICENSE AGREEMENT

This Software License Agreement ("Agreement") is entered into as of January 15, 2026,
by and between TechSolutions Inc. ("Licensor") and Enterprise Corp ("Licensee").

1. LICENSE GRANT

1.1 Grant of License
Licensor hereby grants to Licensee a non-exclusive, non-transferable license to use
the Software (as defined below) for Licensee's internal business operations only.

1.2 Scope of Use
Licensee may install and use the Software on up to 100 workstations within its
organization. The license is restricted to the number of concurrent users specified
in the Order Form.

1.3 Restrictions
Licensee shall not: (a) reverse engineer, decompile, or disassemble the Software;
(b) modify, adapt, or create derivative works; (c) sublicense, rent, lease, or
transfer the Software; (d) remove any proprietary notices.

2. FEES AND PAYMENT

2.1 License Fees
Licensee agrees to pay an annual license fee of $50,000, payable within 30 days
of the invoice date. Late payments will incur interest at 1.5% per month.

2.2 Maintenance and Support
Optional maintenance and support services are available for an additional 20% of
the annual license fee. This includes software updates, patches, and technical support.

3. INTELLECTUAL PROPERTY

3.1 Ownership
All right, title, and interest in and to the Software, including all intellectual
property rights, remain with Licensor. This Agreement does not transfer any ownership
rights to Licensee.

3.2 Confidentiality
Both parties agree to maintain confidentiality of proprietary information disclosed
during the term of this Agreement. Confidential information shall not be disclosed
to third parties without prior written consent.

4. WARRANTY AND DISCLAIMER

4.1 Limited Warranty
Licensor warrants that the Software will perform substantially in accordance with
the documentation for a period of 90 days from delivery.

4.2 Disclaimer
EXCEPT AS EXPRESSLY PROVIDED HEREIN, THE SOFTWARE IS PROVIDED "AS IS" WITHOUT WARRANTY
OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT.

5. LIMITATION OF LIABILITY

IN NO EVENT SHALL LICENSOR BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, OR
CONSEQUENTIAL DAMAGES, INCLUDING LOST PROFITS, LOSS OF DATA, OR BUSINESS INTERRUPTION,
EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES. LICENSOR'S TOTAL LIABILITY SHALL
NOT EXCEED THE FEES PAID BY LICENSEE IN THE 12 MONTHS PRECEDING THE CLAIM.

6. TERM AND TERMINATION

6.1 Term
This Agreement commences on the Effective Date and continues for an initial term of
one (1) year, automatically renewing for successive one-year periods unless terminated.

6.2 Termination for Cause
Either party may terminate this Agreement upon 30 days written notice if the other
party materially breaches any provision and fails to cure within such period.

6.3 Effect of Termination
Upon termination, Licensee shall cease all use of the Software and destroy all copies.
All provisions regarding confidentiality, intellectual property, and liability shall
survive termination.

7. GOVERNING LAW

This Agreement shall be governed by the laws of the State of California, without
regard to conflicts of law principles. Any disputes shall be resolved through
binding arbitration in San Francisco, California.
""",
        "metadata": {
            "jurisdiction": "US-CA",
            "document_type": "software_license",
            "effective_date": "2026-01-15",
            "parties": "TechSolutions Inc, Enterprise Corp"
        }
    },
    {
        "filename": "nda_agreement.txt",
        "content": """NON-DISCLOSURE AGREEMENT

This Non-Disclosure Agreement ("NDA") is made effective as of January 20, 2026,
between Innovation Labs LLC ("Disclosing Party") and Research Partners Inc ("Receiving Party").

RECITALS

The parties wish to explore a potential business relationship concerning advanced
AI technology development. In connection with this relationship, the Disclosing Party
may share confidential and proprietary information with the Receiving Party.

1. DEFINITION OF CONFIDENTIAL INFORMATION

1.1 Confidential Information means any data or information, oral or written, that is
disclosed by the Disclosing Party, including but not limited to:
- Technical data, trade secrets, and know-how
- Business plans, customer lists, and financial information
- Research data, algorithms, source code, and prototypes
- Marketing strategies and product roadmaps

1.2 Exclusions
Confidential Information does not include information that:
(a) Is publicly available through no breach of this Agreement
(b) Was rightfully in Receiving Party's possession prior to disclosure
(c) Is independently developed by Receiving Party without use of Confidential Information
(d) Is rightfully obtained from a third party without restriction

2. OBLIGATIONS OF RECEIVING PARTY

2.1 Non-Disclosure
Receiving Party shall not disclose any Confidential Information to third parties
without prior written consent of the Disclosing Party, except to employees and
consultants who have a legitimate need to know and are bound by similar confidentiality
obligations.

2.2 Protection Measures
Receiving Party shall use the same degree of care to protect Confidential Information
as it uses for its own confidential information, but in no event less than reasonable care.

2.3 Permitted Use
Confidential Information shall be used solely for evaluating and pursuing the
potential business relationship and for no other purpose.

3. TERM AND TERMINATION

3.1 Duration
This Agreement shall remain in effect for a period of five (5) years from the
Effective Date.

3.2 Survival
The obligations of confidentiality shall survive for three (3) years following
termination or expiration of this Agreement.

3.3 Return of Materials
Upon request or termination, Receiving Party shall promptly return or destroy all
Confidential Information and certify such destruction in writing.

4. NO LICENSE GRANTED

Nothing in this Agreement grants any license or rights to Receiving Party in or to
any intellectual property of the Disclosing Party. All Confidential Information
remains the sole property of the Disclosing Party.

5. REMEDIES

5.1 Irreparable Harm
Receiving Party acknowledges that breach of this Agreement may cause irreparable
harm to the Disclosing Party for which monetary damages may be inadequate.

5.2 Injunctive Relief
In the event of breach or threatened breach, the Disclosing Party shall be entitled
to seek injunctive relief in addition to any other remedies available at law or equity.

6. MISCELLANEOUS

6.1 Governing Law
This Agreement shall be governed by the laws of the State of New York, without
regard to conflict of laws provisions.

6.2 Entire Agreement
This Agreement constitutes the entire agreement between the parties concerning
confidentiality and supersedes all prior agreements or understandings.

6.3 Amendment
No amendment or modification shall be valid unless in writing and signed by both parties.

6.4 Severability
If any provision is found invalid or unenforceable, the remaining provisions shall
continue in full force and effect.
""",
        "metadata": {
            "jurisdiction": "US-NY",
            "document_type": "nda",
            "effective_date": "2026-01-20",
            "parties": "Innovation Labs LLC, Research Partners Inc"
        }
    },
    {
        "filename": "service_agreement.txt",
        "content": """PROFESSIONAL SERVICES AGREEMENT

This Professional Services Agreement ("Agreement") is entered into as of January 25, 2026,
between DataConsult Group ("Consultant") and FinanceHub Corporation ("Client").

1. SERVICES

1.1 Scope of Services
Consultant agrees to provide data analytics and business intelligence consulting
services as described in Statement of Work documents ("SOW"). Each SOW shall specify
deliverables, timelines, and acceptance criteria.

1.2 Performance Standards
Consultant shall perform all services in a professional and workmanlike manner,
consistent with industry standards. All deliverables shall meet the specifications
set forth in the applicable SOW.

1.3 Changes to Scope
Any changes to the scope of services must be documented in a written change order
signed by both parties. Additional fees may apply for scope changes.

2. COMPENSATION AND EXPENSES

2.1 Fees
Client shall pay Consultant at the following rates:
- Senior Consultant: $250 per hour
- Consultant: $175 per hour  
- Data Analyst: $125 per hour

2.2 Payment Terms
Consultant shall invoice Client bi-weekly for services performed. Payment is due
within 15 days of invoice date. Overdue amounts accrue interest at 1.5% per month.

2.3 Expenses
Client shall reimburse Consultant for reasonable and necessary expenses incurred
in performing the services, including travel, accommodation, and software licenses.
Expenses over $500 require prior written approval.

3. INTELLECTUAL PROPERTY

3.1 Work Product
All work product, deliverables, and inventions created by Consultant in performing
the services ("Work Product") shall be the exclusive property of Client and shall
be considered "works made for hire."

3.2 Pre-Existing Materials
Consultant retains ownership of any pre-existing materials, methodologies, or tools
used in providing the services. Client receives a non-exclusive license to use such
materials solely in connection with the Work Product.

3.3 Client Materials
Client retains all rights to materials, data, and information provided to Consultant.
Consultant shall use Client materials solely for performing the services under this Agreement.

4. CONFIDENTIALITY

4.1 Confidential Information
Each party acknowledges that it may have access to confidential information of the
other party. Both parties agree to maintain confidentiality and use such information
only for purposes of this Agreement.

4.2 Data Security
Consultant shall implement and maintain appropriate technical and organizational
measures to protect Client's confidential information and personal data in accordance
with applicable data protection laws.

5. REPRESENTATIONS AND WARRANTIES

5.1 Authority
Each party represents that it has full authority to enter into this Agreement and
that execution of this Agreement does not violate any other agreement.

5.2 Professional Qualifications
Consultant represents that its personnel have the necessary skills, experience,
and qualifications to perform the services.

5.3 Warranty Disclaimer
EXCEPT AS EXPRESSLY PROVIDED, CONSULTANT MAKES NO WARRANTIES, EXPRESS OR IMPLIED,
INCLUDING WARRANTIES OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.

6. INDEMNIFICATION

6.1 Consultant Indemnity
Consultant shall indemnify and hold harmless Client from any claims arising from
Consultant's negligence, willful misconduct, or breach of this Agreement.

6.2 Client Indemnity
Client shall indemnify Consultant from claims arising from Client's use of
deliverables in a manner not authorized by this Agreement or applicable law.

7. LIMITATION OF LIABILITY

NEITHER PARTY SHALL BE LIABLE FOR INDIRECT, INCIDENTAL, SPECIAL, OR CONSEQUENTIAL
DAMAGES. CONSULTANT'S TOTAL LIABILITY SHALL NOT EXCEED THE FEES PAID BY CLIENT
IN THE SIX MONTHS PRECEDING THE CLAIM.

8. TERM AND TERMINATION

8.1 Term
This Agreement is effective from the Effective Date and continues until completion
of all SOWs or until terminated by either party.

8.2 Termination for Convenience
Either party may terminate this Agreement upon 30 days written notice. Client shall
pay for all services performed and expenses incurred through the termination date.

8.3 Termination for Cause
Either party may terminate immediately if the other party materially breaches and
fails to cure within 15 days of written notice.

9. INDEPENDENT CONTRACTOR

Consultant is an independent contractor. Nothing in this Agreement creates an
employment, partnership, or joint venture relationship. Consultant is responsible
for all taxes, insurance, and benefits for its personnel.

10. GENERAL PROVISIONS

10.1 Governing Law
This Agreement shall be governed by the laws of the State of Delaware.

10.2 Dispute Resolution
Any disputes shall first be attempted to resolve through good-faith negotiation.
If unresolved within 30 days, disputes shall be submitted to binding arbitration
under AAA Commercial Arbitration Rules.

10.3 Assignment
Neither party may assign this Agreement without prior written consent of the other party.

10.4 Entire Agreement
This Agreement, including all SOWs, constitutes the entire agreement and supersedes
all prior agreements or understandings.
""",
        "metadata": {
            "jurisdiction": "US-DE",
            "document_type": "service_agreement",
            "effective_date": "2026-01-25",
            "parties": "DataConsult Group, FinanceHub Corporation"
        }
    }
]


# Challenging test questions
TEST_QUESTIONS = [
    {
        "category": "Simple Fact Extraction",
        "questions": [
            "What is the annual license fee in the software license agreement?",
            "How long is the warranty period for the software?",
            "What are the hourly rates for different consultant levels?"
        ]
    },
    {
        "category": "Multi-Document Comparison",
        "questions": [
            "Compare the termination notice periods across all three agreements. Which requires the longest notice?",
            "What are the different governing law jurisdictions mentioned across the agreements?",
            "Which agreements include provisions for injunctive relief or similar remedies?"
        ]
    },
    {
        "category": "Complex Reasoning",
        "questions": [
            "If a company wants to license software, get consulting services, and protect confidential information, which combination of agreements would they need and what would be the total initial cost?",
            "What are the key differences between the confidentiality obligations in the NDA versus the software license agreement?",
            "Explain the intellectual property ownership structure across all three agreements - who owns what?"
        ]
    },
    {
        "category": "Specific Clause Extraction",
        "questions": [
            "What specific restrictions are placed on the software licensee?",
            "List all the exclusions from confidential information defined in the NDA.",
            "What happens to work product created under the service agreement?"
        ]
    },
    {
        "category": "Liability and Risk",
        "questions": [
            "What is the maximum liability cap in each agreement and how are they calculated?",
            "What types of damages are explicitly excluded across the agreements?",
            "What are the indemnification obligations in the service agreement?"
        ]
    },
    {
        "category": "Edge Cases",
        "questions": [
            "What happens if someone wants to modify the software?",
            "Can confidential information be shared with employees? Under what conditions?",
            "What is the process for changing the scope of consulting services?"
        ]
    },
    {
        "category": "Out of Scope",
        "questions": [
            "What is the recommended cloud infrastructure for deploying this software?",
            "How should I negotiate a better hourly rate for consultants?",
            "What are the latest data privacy regulations in California?"
        ]
    },
    {
        "category": "Time-Based Questions",
        "questions": [
            "What are all the time-related deadlines mentioned in the software license agreement (payment, warranty, termination)?",
            "How much time does each agreement allow for curing a material breach before termination?",
            "What is the longest and shortest notice period required across all three agreements?"
        ]
    },
    {
        "category": "Payment Terms",
        "questions": [
            "What payment terms and schedules are specified in the software license agreement?",
            "What are the late payment penalties mentioned across all agreements?",
            "Calculate the total annual cost if a client purchased the software license with maintenance and 500 hours of senior consulting services."
        ]
    },
    {
        "category": "Amendments and Changes",
        "questions": [
            "How can the software license agreement be amended or modified?",
            "What is the process for changing the scope of work in the service agreement?",
            "Are there any provisions that allow unilateral changes to any of the agreements?"
        ]
    }
]


async def cleanup_test_data():
    """Clean up previous test data."""
    print("Cleaning up previous test data...")
    async with get_db_session() as session:
        result = await session.execute(select(DocumentChunk))
        chunks = result.scalars().all()
        for chunk in chunks:
            await session.delete(chunk)
        
        result = await session.execute(select(Document))
        docs = result.scalars().all()
        for doc in docs:
            await session.delete(doc)
        
        await session.commit()
        print(f"Cleaned up {len(docs)} documents and {len(chunks)} chunks\n")


async def ingest_documents():
    """Ingest test documents."""
    print("=== Ingesting Legal Documents ===\n")
    
    ingestion = DocumentIngestion(
        storage_path="data/raw",
        auto_chunk=True,
        auto_embed=True
    )
    
    doc_ids = []
    for doc in SAMPLE_DOCUMENTS:
        print(f"Uploading: {doc['filename']}")
        success, error, doc_id = await ingestion.ingest_document(
            filename=doc["filename"],
            file_content=doc["content"].encode('utf-8'),
            metadata=doc["metadata"]
        )
        
        if success:
            doc_ids.append(doc_id)
            print(f"  ✓ Success: {doc_id}")
        else:
            print(f"  ✗ Failed: {error}")
    
    print(f"\nWaiting for processing...")
    await asyncio.sleep(8)
    
    # Verify chunks
    async with get_db_session() as session:
        result = await session.execute(select(DocumentChunk))
        chunks = result.scalars().all()
        print(f"Created {len(chunks)} total chunks across {len(doc_ids)} documents\n")
    
    return doc_ids


async def evaluate_system(prompt_version: str = "v2_direct", notes: str = ""):
    """
    Run comprehensive evaluation with result logging.
    
    Args:
        prompt_version: Version identifier for the prompt being tested
        notes: Additional notes about this evaluation run
    """
    
    await init_db(settings.database_url)
    await cleanup_test_data()
    
    # Initialize results logger
    logger_inst = ResultsLogger()
    
    try:
        # Ingest documents
        doc_ids = await ingest_documents()
        
        # Initialize generator
        print("=== Initializing Answer Generator ===\n")
        generator = AnswerGenerator(
            llm_provider="ollama",
            llm_model="llama3.1:8b",  # Using 8B for production quality
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            enable_reranking=False,  # Disable reranking for better diversity
            temperature=0.3
        )
        await generator.initialize_retrieval()
        print(f"Initialized with model: {generator.llm_client.model_name}")
        print(f"Reranking enabled: {generator.enable_reranking}\n")
        
        # Create evaluation config
        config = EvaluationConfig(
            llm_provider="ollama",
            llm_model="llama3.1:8b",
            retrieval_alpha=0.5,
            retrieval_top_k=5,
            enable_reranking=False,
            temperature=0.3,
            prompt_version=prompt_version
        )
        
        # Generate run ID
        run_id = logger_inst.generate_run_id(config)
        timestamp = datetime.now().isoformat()
        
        # Run evaluation
        print("=" * 80)
        print(f"RAG SYSTEM EVALUATION - RUN ID: {run_id}")
        print("=" * 80)
        print()
        
        results = {
            "total_questions": 0,
            "successful_answers": 0,
            "low_confidence": 0,
            "no_citations": 0,
            "avg_retrieval_time": 0,
            "avg_generation_time": 0,
            "category_scores": {}
        }
        
        all_retrieval_times = []
        all_generation_times = []
        all_question_results = []
        
        for category_data in TEST_QUESTIONS:
            category = category_data["category"]
            questions = category_data["questions"]
            
            print(f"\n{'='*80}")
            print(f"CATEGORY: {category}")
            print(f"{'='*80}\n")
            
            category_results = []
            
            for i, question in enumerate(questions, 1):
                results["total_questions"] += 1
                
                print(f"\nQuestion {i}: {question}")
                print("-" * 80)
                
                # Retry logic for rate limiting
                retry_count = 0
                answer = None
                
                while retry_count <= (MAX_RETRIES if ENABLE_RETRY else 0):
                    try:
                        answer = await generator.generate_answer(question)
                        
                        # Collect metrics
                        all_retrieval_times.append(answer.retrieval_time_ms)
                        all_generation_times.append(answer.generation_time_ms)
                        
                        # Print answer
                        print(f"\nAnswer:\n{answer.answer}\n")
                        print(f"Confidence: {answer.confidence:.2f}")
                        print(f"Citations: {len(answer.citations)}")
                        print(f"Timing: R={answer.retrieval_time_ms:.0f}ms, G={answer.generation_time_ms:.0f}ms")
                        
                        # Show top citations
                        if answer.citations:
                            print(f"\nTop Citations:")
                            for j, cit in enumerate(answer.citations[:3], 1):
                                print(f"  [{j}] {cit.source_doc.split('_')[1]} - Section {cit.section} (score: {cit.score:.2f})")
                        
                        # Track metrics
                        if answer.confidence >= 0.5:
                            results["successful_answers"] += 1
                        else:
                            results["low_confidence"] += 1
                        
                        if not answer.citations:
                            results["no_citations"] += 1
                        
                        category_results.append({
                            "question": question,
                            "confidence": answer.confidence,
                            "citations": len(answer.citations),
                            "answer_length": len(answer.answer)
                        })
                        
                        # Store detailed result
                        all_question_results.append(QuestionResult(
                            question=question,
                            category=category,
                            answer=answer.answer,
                            confidence=answer.confidence,
                            citations_count=len(answer.citations),
                            retrieval_time_ms=answer.retrieval_time_ms,
                            generation_time_ms=answer.generation_time_ms,
                            answer_length=len(answer.answer)
                        ))
                        
                        # Success - break retry loop
                        break
                        
                    except Exception as e:
                        error_msg = str(e)
                        
                        # Check if it's a rate limit error (429)
                        if "429" in error_msg and "quota" in error_msg.lower() and ENABLE_RETRY:
                            retry_count += 1
                            
                            # Extract retry delay from error message
                            retry_match = re.search(r'retry in (\d+(?:\.\d+)?)', error_msg.lower())
                            retry_delay = float(retry_match.group(1)) if retry_match else DEFAULT_RETRY_DELAY
                            
                            if retry_count <= MAX_RETRIES:
                                print(f"\n⚠ Rate limit hit. Retry {retry_count}/{MAX_RETRIES} in {retry_delay:.0f}s...")
                                time.sleep(retry_delay)
                                continue
                        
                        # Non-retryable error or max retries exceeded
                        print(f"\n✗ ERROR: {error_msg}")
                        category_results.append({
                            "question": question,
                            "error": error_msg
                        })
                        break
                
                print()
            
            # Category summary
            avg_conf = sum(r.get("confidence", 0) for r in category_results) / len(category_results)
            results["category_scores"][category] = {
                "avg_confidence": avg_conf,
                "questions": len(questions)
            }
        
        # Final summary
        print("\n" + "=" * 80)
        print("EVALUATION SUMMARY")
        print("=" * 80)
        print(f"\nTotal Questions: {results['total_questions']}")
        print(f"Successful Answers (confidence ≥ 0.5): {results['successful_answers']}")
        print(f"Low Confidence Answers: {results['low_confidence']}")
        print(f"Answers without Citations: {results['no_citations']}")
        
        # Save results
        evaluation_run = EvaluationRun(
            run_id=run_id,
            timestamp=timestamp,
            config=config,
            total_questions=results['total_questions'],
            high_confidence_count=results['successful_answers'],
            low_confidence_count=results['low_confidence'],
            avg_confidence=sum(r.confidence for r in all_question_results) / len(all_question_results),
            avg_retrieval_time_ms=sum(all_retrieval_times) / len(all_retrieval_times),
            avg_generation_time_ms=sum(all_generation_times) / len(all_generation_times),
            category_scores=results['category_scores'],
            question_results=all_question_results,
            notes=notes
        )
        
        saved_file = logger_inst.save_run(evaluation_run)
        
        if all_retrieval_times:
            print(f"\nAverage Retrieval Time: {sum(all_retrieval_times)/len(all_retrieval_times):.0f}ms")
            print(f"Average Generation Time: {sum(all_generation_times)/len(all_generation_times):.0f}ms")
        
        print(f"\nCategory Performance:")
        for cat, score in results["category_scores"].items():
            print(f"  {cat}: {score['avg_confidence']:.2f} avg confidence ({score['questions']} questions)")
        
        print("\n" + "=" * 80)
        print("EVALUATION COMPLETE")
        print("=" * 80)
        
        print(f"\n✅ Results saved to: {saved_file}")
        print(f"📊 Run ID: {run_id}")
        print(f"🕐 Timestamp: {timestamp}")
        
        # Show comparison with previous run if available
        history = logger_inst.get_history()
        if len(history) > 1:
            previous_run_id = history[-2]['run_id']
            print(f"\n{'='*80}")
            print("COMPARISON WITH PREVIOUS RUN")
            print(f"{'='*80}")
            comparison = logger_inst.compare_runs(previous_run_id, run_id)
            print(f"\nPrevious: {comparison['run_1']['config']} - {comparison['run_1']['success_rate']}")
            print(f"Current:  {comparison['run_2']['config']} - {comparison['run_2']['success_rate']}")
            print(f"\nChange: {comparison['improvements']['success_rate_change']} (confidence: {comparison['improvements']['confidence_change']})")
            if comparison['improvements']['is_improvement']:
                print("✅ IMPROVEMENT")
            else:
                print("⚠️ NO IMPROVEMENT")
        
    finally:
        await close_db()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run RAG system evaluation')
    parser.add_argument('--version', default='v2_direct', help='Prompt version identifier')
    parser.add_argument('--notes', default='', help='Notes about this evaluation run')
    
    args = parser.parse_args()
    
    asyncio.run(evaluate_system(prompt_version=args.version, notes=args.notes))
