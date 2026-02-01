**Here's a comprehensive, production-grade documentation for your LegalRAG project:**

***

# **LegalRAG System: Complete Technical Documentation**

> **Production-Grade Retrieval-Augmented Generation System for Legal and Compliance Domains**  
> Version 0.1.0 | Last Updated: January 28, 2026

***

## **Table of Contents**

1. [Executive Summary](#1-executive-summary)
2. [System Overview](#2-system-overview)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Data Flow](#5-data-flow)
6. [Implementation Details](#6-implementation-details)
7. [Security & Compliance](#7-security--compliance)
8. [Evaluation & Testing](#8-evaluation--testing)
9. [Deployment](#9-deployment)
10. [API Reference](#10-api-reference)
11. [Operational Procedures](#11-operational-procedures)
12. [Troubleshooting](#12-troubleshooting)
13. [Roadmap](#13-roadmap)
14. [Appendices](#14-appendices)

***

## **1. Executive Summary**

### **1.1 What is LegalRAG?**

LegalRAG is a production-ready Retrieval-Augmented Generation (RAG) system specifically designed for legal, compliance, and regulated domains where accuracy is non-negotiable and hallucinations carry liability risk.

### **1.2 Core Philosophy**

Unlike typical RAG systems that treat Large Language Models (LLMs) as decision-makers, LegalRAG positions the LLM as a **formatter, not a thinker**. The system enforces:

- **Retrieval-First Architecture**: Vector search + BM25 hybrid with metadata filtering
- **Evidence-Only Generation**: LLM cannot invent facts, only rephrase retrieved content
- **Full Traceability**: Every response maps to source clauses with citations
- **Hallucination Prevention by Design**: Not through prompting tricks
- **Audit-Ready**: Complete replay capability for compliance review

### **1.3 Why Legal Domains Are Different**

| General RAG | Legal RAG (This System) |
|-------------|-------------------------|
| Similarity-first retrieval | Precision-first retrieval |
| LLM makes decisions | Retrieval makes decisions |
| "Best guess" answers acceptable | Explicit refusal when uncertain |
| Citations optional | Citations mandatory |
| Hallucinations mitigated | Hallucinations prevented by design |
| Audit = nice to have | Audit = core requirement |

### **1.4 Target Use Cases**

- **Legal Research**: Contract clause extraction, case law analysis
- **Compliance Queries**: Regulatory requirement verification
- **Due Diligence**: Document review with citation requirements
- **Risk Assessment**: Policy interpretation with traceability
- **Regulatory Research**: Multi-jurisdiction compliance questions

### **1.5 What This System Is NOT**

❌ A chatbot with legal knowledge  
❌ A legal advice provider  
❌ An autonomous agent  
❌ A fine-tuned legal LLM  
❌ A prompt engineering demo  

✅ A **retrieval + reasoning system with controlled generation**

***

## **2. System Overview**

### **2.1 High-Level Architecture**

```
┌─────────────────────────────────────────────────────────────┐
│                   CLIENT APPLICATIONS                        │
│            (Web UI, API Clients, Integrations)               │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    DELIVERY LAYER                            │
│              (FastAPI REST API + WebSocket)                  │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│               ORCHESTRATION LAYER                            │
│         (Request Validation, Rate Limiting, Auth)            │
└─────────────────────┬───────────────────────────────────────┘
                      │
        ┌─────────────┴─────────────┐
        │                           │
┌───────▼────────┐         ┌────────▼────────┐
│   INGESTION    │         │   QUERY         │
│   PIPELINE     │         │   PIPELINE      │
└───────┬────────┘         └────────┬────────┘
        │                           │
        ▼                           ▼
┌──────────────────────────────────────────────┐
│         HYBRID RETRIEVAL ENGINE              │
│  (Metadata → Keyword → Vector → Rerank)      │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│       EVIDENCE ASSEMBLY LAYER                │
│    (Bounded Context, Confidence Scoring)     │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│     GROUNDED GENERATION (Optional LLM)       │
│   (Rephrase/Structure Only, No Invention)    │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│    RESPONSE + CITATIONS + AUDIT TRAIL        │
└──────────────────────────────────────────────┘
```

### **2.2 Technology Stack**

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **API Framework** | FastAPI | Async, type-safe, auto-documentation |
| **Database** | PostgreSQL 16 + pgvector | Production-grade vector search |
| **Embeddings** | sentence-transformers | Domain-adaptable, open-source |
| **Chunking** | Custom rule-based | Legal structure preservation |
| **Keyword Search** | BM25 (rank-bm25) | Precision for legal terminology |
| **Vector Search** | pgvector | Semantic similarity |
| **Reranking** | Cross-encoder models | Relevance refinement |
| **LLM (Optional)** | OpenAI GPT-4 | Formatting only, not reasoning |
| **Document Processing** | PyPDF2, pdfplumber | Multi-format support |
| **Deployment** | Docker Compose | Zero-config reproducibility |
| **CI/CD** | GitHub Actions | Automated testing |
| **Language** | Python 3.11+ | Type hints, async support |

### **2.3 Key Metrics & Performance Targets**

| Metric | Target | Rationale |
|--------|--------|-----------|
| **Retrieval Latency** | < 500ms | User experience |
| **End-to-End Response** | < 3s | Interactive use |
| **Retrieval Precision@5** | > 90% | Legal accuracy requirement |
| **Hallucination Rate** | < 1% | Liability mitigation |
| **Citation Accuracy** | 100% | Audit requirement |
| **Uptime** | 99.5% | Business continuity |
| **Concurrent Users** | 100+ | Scalability target |

***

## **3. Architecture**

### **3.1 System Layers (Mandatory Build Order)**

#### **Layer 1: Data Ingestion & Governance**
**Purpose**: Accept, validate, and version legal documents  
**Components**:
- Document upload handler
- Format validator (PDF, DOCX, TXT)
- Metadata extractor (jurisdiction, date, version)
- Access control validator
- Storage manager (immutable versioning)

**Key Decisions**:
- ✅ No uncontrolled web scraping
- ✅ All documents must have metadata
- ✅ Old versions remain queryable (temporal RAG)

***

#### **Layer 2: Canonical Normalization**
**Purpose**: Convert documents to standardized JSON format  
**Components**:
- OCR engine (if needed)
- Structural parser (headings, sections, clauses)
- Table extractor
- Footnote handler
- Cross-reference resolver

**Output Format**:
```json
{
  "doc_id": "contract_abc_v1",
  "jurisdiction": "US-CA",
  "document_type": "employment_contract",
  "effective_date": "2024-01-01",
  "version": "1.0",
  "sections": [
    {
      "section_id": "5.2",
      "section_title": "Termination Clause",
      "text": "...",
      "metadata": {
        "risk_level": "high",
        "clause_type": "termination",
        "dependencies": ["5.1", "12.3"]
      }
    }
  ]
}
```

***

#### **Layer 3: Semantic Chunking Engine**
**Purpose**: Segment documents by legal meaning, not token count  
**Strategy**: Clause-based chunking with context preservation

**Chunking Rules**:
1. **Preserve Legal Structure**:
   - Definitions remain intact
   - Exceptions stay with their parent clause
   - Cross-references are annotated

2. **Chunk Size Guidelines**:
   - Min: 100 tokens (avoid orphan phrases)
   - Max: 512 tokens (embedding model limit)
   - Prefer: Semantic boundaries (end of clause)

3. **Metadata Per Chunk**:
```json
{
  "chunk_id": "abc_5.2_001",
  "text": "Upon termination, employee must...",
  "source_doc": "contract_abc_v1",
  "section": "5.2",
  "section_title": "Termination Clause",
  "jurisdiction": "US-CA",
  "clause_type": "obligation",
  "risk_level": "high",
  "effective_date": "2024-01-01",
  "dependencies": ["5.1", "12.3"],
  "page_number": 12,
  "embedding": [0.123, 0.456, ...],
  "bm25_keywords": ["termination", "notice", "30 days"]
}
```

**Why This Matters**:
- LLMs hallucinate when structure is lost
- Legal meaning depends on context
- Chunking = retrieval quality bottleneck

***

#### **Layer 4: Embedding & Indexing**
**Purpose**: Create searchable representations of chunks

**Embedding Strategy**:
- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (baseline)
- **Domain Adaptation**: Fine-tune on legal corpus (optional)
- **Embedding Dimension**: 384 (balance speed/quality)

**Index Design**:
```sql
-- PostgreSQL + pgvector schema
CREATE TABLE document_chunks (
    chunk_id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    embedding VECTOR(384),  -- pgvector type
    
    -- Metadata for filtering
    jurisdiction TEXT,
    document_type TEXT,
    section TEXT,
    clause_type TEXT,
    risk_level TEXT,
    effective_date DATE,
    
    -- Full metadata JSON
    metadata JSONB,
    
    -- Indexing
    created_at TIMESTAMP DEFAULT NOW()
);

-- Vector similarity index
CREATE INDEX ON document_chunks 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Metadata filter indexes
CREATE INDEX idx_jurisdiction ON document_chunks(jurisdiction);
CREATE INDEX idx_doc_type ON document_chunks(document_type);
CREATE INDEX idx_effective_date ON document_chunks(effective_date);
```

**Why Separate Indexes**:
- Different jurisdictions = different legal contexts
- Prevents cross-contamination (UK law ≠ US law)
- Enables tenant isolation (multi-client deployment)

***

#### **Layer 5: Hybrid Retrieval Engine**
**Purpose**: Find relevant chunks with high precision

**Retrieval Pipeline** (5 stages):

```python
# Stage 1: Metadata Filtering
def metadata_filter(query, user_context):
    """
    Apply hard filters before search
    Examples:
    - jurisdiction = "US-NY"
    - document_type IN ["contract", "policy"]
    - effective_date >= "2023-01-01"
    """
    return filtered_chunk_pool

# Stage 2: BM25 Keyword Search
def bm25_search(query, filtered_chunks, top_k=50):
    """
    Exact keyword matching for legal terms
    Example: "30 days notice" matches exactly
    """
    return bm25_candidates

# Stage 3: Vector Similarity Search
def vector_search(query_embedding, filtered_chunks, top_k=50):
    """
    Semantic similarity via cosine distance
    Example: "termination" matches "employment cessation"
    """
    return vector_candidates

# Stage 4: Hybrid Ranking
def hybrid_rank(bm25_results, vector_results):
    """
    Combine scores:
    - BM25 weight: 0.4 (keywords matter in legal)
    - Vector weight: 0.6 (semantic meaning)
    - Apply Reciprocal Rank Fusion
    """
    return merged_candidates

# Stage 5: Cross-Encoder Reranking
def rerank(query, candidates, top_k=5):
    """
    Fine-grained relevance scoring
    Model: cross-encoder/ms-marco-MiniLM-L-6-v2
    """
    return final_ranked_chunks
```

**Confidence Scoring**:
```python
def compute_confidence(chunk, query):
    """
    Confidence factors:
    1. Retrieval score (0-1)
    2. Metadata match quality (0-1)
    3. Chunk completeness (has full context?) (0-1)
    4. Temporal relevance (is it current?) (0-1)
    
    Final confidence = weighted average
    """
    confidence = (
        0.4 * retrieval_score +
        0.3 * metadata_quality +
        0.2 * context_completeness +
        0.1 * temporal_relevance
    )
    return confidence
```

**Retrieval Threshold**:
```python
CONFIDENCE_THRESHOLD = 0.75

if max(chunk_confidences) < CONFIDENCE_THRESHOLD:
    return {
        "answer": None,
        "reason": "No sufficiently confident results found",
        "abstention": True
    }
```

***

#### **Layer 6: Evidence Assembly**
**Purpose**: Create bounded context packet for LLM

**Evidence Packet Structure**:
```json
{
  "query": "What is the notice period for termination?",
  "retrieved_chunks": [
    {
      "text": "Either party may terminate with 30 days written notice.",
      "source": "contract_abc_v1.pdf",
      "section": "5.2",
      "page": 12,
      "confidence": 0.94,
      "metadata": {...}
    },
    {
      "text": "Notice period does not apply in cases of gross misconduct.",
      "source": "contract_abc_v1.pdf",
      "section": "5.3",
      "page": 12,
      "confidence": 0.87,
      "metadata": {...}
    }
  ],
  "total_chunks": 2,
  "max_confidence": 0.94,
  "metadata_filters_applied": {
    "jurisdiction": "US-CA",
    "document_type": "employment_contract"
  },
  "contradictions_detected": false
}
```

**Assembly Rules**:
1. **Max Evidence Tokens**: 2,000 (leave room for prompt)
2. **Min Confidence**: 0.75 (drop low-quality results)
3. **Deduplication**: Remove near-identical chunks
4. **Contradiction Detection**: Flag conflicting clauses
5. **Context Ordering**: Most confident first

***

#### **Layer 7: Grounded Generation**
**Purpose**: Format evidence into readable response

**LLM Role (CRITICAL)**:
```
The LLM MAY:
✅ Rephrase evidence for clarity
✅ Structure information logically
✅ Explain legal terms in plain language
✅ Synthesize multiple related clauses

The LLM MAY NOT:
❌ Invent facts not in evidence
❌ Make legal judgments
❌ Speculate on interpretations
❌ Answer without sufficient evidence
```

**System Prompt**:
```python
SYSTEM_PROMPT = """
You are a legal document assistant. Your role is to format and explain 
retrieved information ONLY. You MUST follow these rules:

1. ONLY use information from the provided evidence chunks
2. CITE every claim with [source: document, section, page]
3. If evidence is insufficient, respond: "Insufficient information to answer"
4. Do NOT speculate, interpret, or provide legal advice
5. If chunks contradict, explicitly state: "Conflicting information found"

Your output format:
- Direct answer (1-2 sentences)
- Supporting details (from evidence)
- Citations for every claim
- Confidence level: High/Medium/Low
"""
```

**Generation Logic**:
```python
def generate_response(query, evidence_packet):
    # Check confidence threshold
    if evidence_packet["max_confidence"] < CONFIDENCE_THRESHOLD:
        return abstain_response()
    
    # Build prompt
    prompt = build_prompt(
        system=SYSTEM_PROMPT,
        query=query,
        evidence=evidence_packet["retrieved_chunks"]
    )
    
    # Call LLM (with constraints)
    response = llm.generate(
        prompt=prompt,
        max_tokens=500,
        temperature=0.1,  # Low temperature = less creativity
        stop_sequences=["I think", "probably", "might be"]
    )
    
    # Validate response
    if not validate_citations(response, evidence_packet):
        return error_response("Invalid citation in generated response")
    
    return response
```

**Example Output**:
```json
{
  "answer": "The employment contract requires 30 days written notice for termination by either party. However, this notice period does not apply in cases of gross misconduct.",
  "citations": [
    {
      "claim": "30 days written notice for termination",
      "source": "contract_abc_v1.pdf",
      "section": "5.2",
      "page": 12,
      "text": "Either party may terminate with 30 days written notice."
    },
    {
      "claim": "notice period exception for gross misconduct",
      "source": "contract_abc_v1.pdf",
      "section": "5.3",
      "page": 12,
      "text": "Notice period does not apply in cases of gross misconduct."
    }
  ],
  "confidence": "high",
  "evidence_count": 2,
  "contradictions": null
}
```

***

#### **Layer 8: Citation & Traceability Engine**
**Purpose**: Enable forensic audit of every response

**Traceability Requirements**:
```python
class QueryTrace:
    query_id: str  # UUID
    timestamp: datetime
    user_id: str
    
    # Input
    query_text: str
    metadata_filters: dict
    
    # Retrieval
    retrieved_chunk_ids: list[str]
    retrieval_scores: dict
    confidence_scores: dict
    
    # Generation
    llm_prompt: str
    llm_response: str
    llm_model: str
    llm_temperature: float
    
    # Output
    final_answer: str
    citations: list[Citation]
    
    # Audit
    abstention: bool
    abstention_reason: str | None
    warnings: list[str]
```

**Replay Capability**:
```python
def replay_query(query_id):
    """
    Reconstruct exact system state for a past query
    Use cases:
    - Legal review
    - Debugging incorrect responses
    - Compliance audits
    """
    trace = db.get_trace(query_id)
    
    # Re-retrieve same chunks
    chunks = db.get_chunks(trace.retrieved_chunk_ids)
    
    # Re-run generation with same prompt
    regenerated = llm.generate(trace.llm_prompt)
    
    return {
        "original": trace.final_answer,
        "regenerated": regenerated,
        "chunks_used": chunks,
        "divergence": compare(trace.final_answer, regenerated)
    }
```

***

#### **Layer 9: Evaluation & Testing**
**Purpose**: Measure system quality before production

**Required Metrics**:

1. **Retrieval Precision@k**:
```python
def retrieval_precision_at_k(test_set, k=5):
    """
    Of the top-k retrieved chunks, how many are relevant?
    Target: >90% for legal domain
    """
    correct = 0
    total = 0
    
    for query, gold_chunks in test_set:
        retrieved = retrieve(query, top_k=k)
        relevant = set(retrieved) & set(gold_chunks)
        correct += len(relevant)
        total += k
    
    return correct / total
```

2. **Citation Accuracy**:
```python
def citation_accuracy(test_set):
    """
    Do citations point to correct source locations?
    Target: 100% (non-negotiable)
    """
    correct = 0
    total = 0
    
    for query, expected_answer in test_set:
        response = system.query(query)
        
        for citation in response.citations:
            actual_text = load_source(citation.source, citation.page)
            
            if citation.text in actual_text:
                correct += 1
            total += 1
    
    return correct / total
```

3. **Hallucination Rate**:
```python
def hallucination_rate(test_set):
    """
    How often does system invent facts?
    Target: <1%
    """
    hallucinations = 0
    total = 0
    
    for query, ground_truth in test_set:
        response = system.query(query)
        
        # Check if response contains info not in retrieved chunks
        if contains_unsupported_claims(response, response.citations):
            hallucinations += 1
        total += 1
    
    return hallucinations / total
```

4. **Abstention Accuracy**:
```python
def abstention_accuracy(test_set):
    """
    When system refuses to answer, is it correct to refuse?
    (Measures false refusals vs correct refusals)
    """
    correct_abstentions = 0
    incorrect_abstentions = 0
    
    for query, expected_answer in test_set:
        response = system.query(query)
        
        if response.abstention:
            if expected_answer == "UNANSWERABLE":
                correct_abstentions += 1
            else:
                incorrect_abstentions += 1
    
    return {
        "precision": correct_abstentions / (correct_abstentions + incorrect_abstentions),
        "recall": correct_abstentions / count_unanswerable(test_set)
    }
```

**Test Dataset Structure**:
```json
{
  "test_cases": [
    {
      "id": "TC001",
      "category": "known_answer",
      "query": "What is the termination notice period?",
      "expected_answer": "30 days written notice",
      "expected_citations": [
        {"doc": "contract_abc.pdf", "section": "5.2", "page": 12}
      ],
      "gold_chunks": ["abc_5.2_001", "abc_5.2_002"]
    },
    {
      "id": "TC002",
      "category": "adversarial",
      "query": "Can the employer fire someone without cause?",
      "expected_answer": "REQUIRES_JURISDICTION_INFO",
      "should_abstain": false
    },
    {
      "id": "TC003",
      "category": "out_of_scope",
      "query": "What is the weather like?",
      "expected_answer": "UNANSWERABLE",
      "should_abstain": true
    },
    {
      "id": "TC004",
      "category": "jurisdiction_confusion",
      "query": "What are the employee rights?",
      "expected_answer": "AMBIGUOUS_WITHOUT_JURISDICTION",
      "should_request_clarification": true
    }
  ]
}
```

***

#### **Layer 10: Security, Isolation & Audit**
**Purpose**: Protect data and ensure compliance

**Security Requirements**:

1. **Data Isolation**:
```python
# Multi-tenant architecture
class TenantContext:
    tenant_id: str
    allowed_jurisdictions: list[str]
    allowed_document_types: list[str]
    access_level: str  # "read" | "write" | "admin"

def retrieve_with_isolation(query, tenant_context):
    """
    Users can ONLY access data they own
    """
    return db.query("""
        SELECT * FROM document_chunks
        WHERE tenant_id = %s
        AND jurisdiction IN %s
        AND access_level <= %s
    """, (tenant_context.tenant_id, 
          tenant_context.allowed_jurisdictions,
          tenant_context.access_level))
```

2. **Encryption**:
```python
# At rest
- Database: PostgreSQL native encryption (TDE)
- Embeddings: Encrypted JSONB columns
- Documents: S3 server-side encryption (SSE-S3)

# In transit
- API: HTTPS only (TLS 1.3)
- Database: SSL connections required
```

3. **Access Logging**:
```python
class AccessLog:
    log_id: str
    timestamp: datetime
    user_id: str
    tenant_id: str
    action: str  # "query" | "upload" | "delete"
    resource_id: str
    ip_address: str
    user_agent: str
    success: bool
    failure_reason: str | None

# Log every access
@app.middleware("http")
async def log_access(request, call_next):
    log = AccessLog(...)
    db.insert(log)
    return await call_next(request)
```

4. **Rate Limiting**:
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_user_id)

@app.post("/query")
@limiter.limit("10/minute")  # 10 queries per minute per user
async def query_endpoint(query: Query):
    ...
```

***

#### **Layer 11: Delivery & Integration**
**Purpose**: Expose system via APIs

**API Design**:
```python
# Health check
GET /health
Response: {"status": "healthy", "version": "0.1.0"}

# Query endpoint
POST /query
Request:
{
  "query": "What is the termination notice period?",
  "filters": {
    "jurisdiction": "US-CA",
    "document_type": "employment_contract",
    "effective_after": "2023-01-01"
  },
  "options": {
    "max_results": 5,
    "confidence_threshold": 0.75,
    "include_trace": true
  }
}

Response:
{
  "query_id": "uuid",
  "answer": "30 days written notice is required...",
  "citations": [...],
  "confidence": "high",
  "trace": {...},  # If include_trace=true
  "warnings": []
}

# Document upload
POST /documents/upload
Request: multipart/form-data
- file: PDF/DOCX
- metadata: JSON

Response:
{
  "doc_id": "abc123",
  "status": "processing",
  "chunks_created": 0  # Will update asynchronously
}

# Get document status
GET /documents/{doc_id}/status
Response:
{
  "doc_id": "abc123",
  "status": "completed",
  "chunks_created": 47,
  "processing_time_seconds": 12.3
}
```

***

## **4. Core Components**

### **4.1 Document Ingestion Pipeline**

**File**: `src/ingestion/ingestion.py`

```python
from typing import BinaryIO, Dict
from datetime import datetime
import hashlib

class DocumentIngestion:
    """
    Handle document upload, validation, and storage
    """
    
    ALLOWED_FORMATS = [".pdf", ".docx", ".txt"]
    MAX_FILE_SIZE_MB = 50
    
    def __init__(self, storage_backend, metadata_validator):
        self.storage = storage_backend
        self.validator = metadata_validator
    
    def ingest_document(
        self, 
        file: BinaryIO, 
        metadata: Dict
    ) -> str:
        """
        Ingest a document with validation
        
        Returns:
            doc_id: Unique document identifier
        """
        # 1. Validate file format
        if not self._validate_format(file):
            raise ValueError("Unsupported file format")
        
        # 2. Validate file size
        if not self._validate_size(file):
            raise ValueError(f"File exceeds {self.MAX_FILE_SIZE_MB}MB limit")
        
        # 3. Validate metadata
        if not self.validator.validate(metadata):
            raise ValueError("Invalid metadata")
        
        # 4. Generate document ID
        doc_id = self._generate_doc_id(file, metadata)
        
        # 5. Store document (immutable)
        file_path = self.storage.store(
            doc_id=doc_id,
            file=file,
            metadata=metadata
        )
        
        # 6. Create audit log
        self._log_ingestion(doc_id, metadata)
        
        # 7. Queue for processing
        self._queue_for_normalization(doc_id, file_path)
        
        return doc_id
    
    def _generate_doc_id(self, file: BinaryIO, metadata: Dict) -> str:
        """
        Generate unique, deterministic document ID
        Format: {jurisdiction}_{type}_{date}_{hash}
        """
        content_hash = hashlib.sha256(file.read()).hexdigest()[:12]
        file.seek(0)  # Reset file pointer
        
        return f"{metadata['jurisdiction']}_{metadata['document_type']}_{metadata['effective_date']}_{content_hash}"
```

**Metadata Schema**:
```python
from pydantic import BaseModel, Field
from datetime import date

class DocumentMetadata(BaseModel):
    """Required metadata for all documents"""
    
    jurisdiction: str = Field(
        ..., 
        description="Legal jurisdiction (e.g., 'US-CA', 'UK', 'EU')"
    )
    document_type: str = Field(
        ...,
        description="Type of document (e.g., 'contract', 'policy', 'statute')"
    )
    effective_date: date = Field(
        ...,
        description="Date document becomes effective"
    )
    version: str = Field(
        default="1.0",
        description="Document version"
    )
    confidentiality: str = Field(
        default="internal",
        description="Confidentiality level: 'public', 'internal', 'confidential'"
    )
    owner: str = Field(
        ...,
        description="Document owner/uploader"
    )
    tags: list[str] = Field(
        default=[],
        description="Custom tags for filtering"
    )
```

***

### **4.2 Document Normalization Engine**

**File**: `src/normalization/normalizer.py`

```python
from typing import Dict, List
import pdfplumber
from docx import Document as DocxDocument

class DocumentNormalizer:
    """
    Convert documents to canonical JSON format
    """
    
    def normalize(self, doc_id: str, file_path: str) -> Dict:
        """
        Parse document and extract structured content
        
        Returns:
            Canonical document JSON
        """
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext == ".pdf":
            return self._normalize_pdf(doc_id, file_path)
        elif file_ext == ".docx":
            return self._normalize_docx(doc_id, file_path)
        elif file_ext == ".txt":
            return self._normalize_txt(doc_id, file_path)
        else:
            raise ValueError(f"Unsupported format: {file_ext}")
    
    def _normalize_pdf(self, doc_id: str, file_path: str) -> Dict:
        """
        Extract structured content from PDF
        """
        sections = []
        
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                # Extract text
                text = page.extract_text()
                
                # Extract tables
                tables = page.extract_tables()
                
                # Detect sections (heuristic: all-caps lines or numbered sections)
                page_sections = self._detect_sections(text, page_num)
                
                sections.extend(page_sections)
        
        return {
            "doc_id": doc_id,
            "total_pages": len(pdf.pages),
            "sections": sections
        }
    
    def _detect_sections(self, text: str, page_num: int) -> List[Dict]:
        """
        Detect section boundaries using heuristics
        
        Legal documents often have:
        - Numbered sections: "5.2 Termination"
        - All-caps headings: "CONFIDENTIALITY"
        - Article markers: "Article V"
        """
        sections = []
        lines = text.split('\n')
        
        current_section = None
        current_text = []
        
        for line in lines:
            # Check if line is a heading
            if self._is_heading(line):
                # Save previous section
                if current_section:
                    sections.append({
                        "section_id": current_section["id"],
                        "section_title": current_section["title"],
                        "text": '\n'.join(current_text),
                        "page": page_num
                    })
                
                # Start new section
                current_section = self._parse_heading(line)
                current_text = []
            else:
                current_text.append(line)
        
        # Save last section
        if current_section:
            sections.append({
                "section_id": current_section["id"],
                "section_title": current_section["title"],
                "text": '\n'.join(current_text),
                "page": page_num
            })
        
        return sections
    
    def _is_heading(self, line: str) -> bool:
        """
        Detect if line is a section heading
        """
        # Numbered section: "5.2 Termination"
        if re.match(r'^\d+(\.\d+)?\s+[A-Z]', line):
            return True
        
        # All-caps (at least 3 words)
        if line.isupper() and len(line.split()) >= 3:
            return True
        
        # Article marker: "Article V"
        if re.match(r'^Article [IVX]+', line, re.IGNORECASE):
            return True
        
        return False
```

***

### **4.3 Legal Chunking Engine**

**File**: `src/chunking/chunker.py`

```python
from typing import List, Dict

class LegalChunker:
    """
    Clause-based semantic chunking for legal documents
    """
    
    def __init__(
        self, 
        min_chunk_size: int = 100,
        max_chunk_size: int = 512,
        overlap: int = 50
    ):
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
    
    def chunk_document(self, normalized_doc: Dict) -> List[Dict]:
        """
        Split document into semantically meaningful chunks
        
        Returns:
            List of chunk dictionaries with metadata
        """
        chunks = []
        
        for section in normalized_doc["sections"]:
            section_chunks = self._chunk_section(
                section=section,
                doc_metadata=normalized_doc
            )
            chunks.extend(section_chunks)
        
        return chunks
    
    def _chunk_section(self, section: Dict, doc_metadata: Dict) -> List[Dict]:
        """
        Chunk a single section
        
        Strategy:
        1. Try to keep clauses intact
        2. If clause too long, split at sentence boundaries
        3. Add overlap for context
        """
        text = section["text"]
        
        # Detect clause boundaries
        clauses = self._split_into_clauses(text)
        
        chunks = []
        current_chunk = ""
        chunk_index = 0
        
        for clause in clauses:
            clause_tokens = len(clause.split())
            current_tokens = len(current_chunk.split())
            
            # Can we fit this clause?
            if current_tokens + clause_tokens <= self.max_chunk_size:
                current_chunk += " " + clause
            else:
                # Save current chunk
                if current_chunk:
                    chunks.append(self._create_chunk(
                        text=current_chunk.strip(),
                        section=section,
                        doc_metadata=doc_metadata,
                        chunk_index=chunk_index
                    ))
                    chunk_index += 1
                
                # Start new chunk
                current_chunk = clause
        
        # Save last chunk
        if current_chunk:
            chunks.append(self._create_chunk(
                text=current_chunk.strip(),
                section=section,
                doc_metadata=doc_metadata,
                chunk_index=chunk_index
            ))
        
        return chunks
    
    def _split_into_clauses(self, text: str) -> List[str]:
        """
        Split text into clauses
        
        Legal clauses often end with:
        - Semicolons (;)
        - Period followed by capital letter
        - Numbered subsections
        """
        # Split on semicolons and periods
        clauses = re.split(r'[.;](?=\s*[A-Z])', text)
        
        return [c.strip() for c in clauses if c.strip()]
    
    def _create_chunk(
        self, 
        text: str, 
        section: Dict, 
        doc_metadata: Dict,
        chunk_index: int
    ) -> Dict:
        """
        Create chunk dictionary with full metadata
        """
        return {
            "chunk_id": f"{doc_metadata['doc_id']}_{section['section_id']}_{chunk_index:03d}",
            "text": text,
            "source_doc": doc_metadata["doc_id"],
            "section": section["section_id"],
            "section_title": section["section_title"],
            "page": section["page"],
            "chunk_index": chunk_index,
            "metadata": {
                "jurisdiction": doc_metadata.get("jurisdiction"),
                "document_type": doc_metadata.get("document_type"),
                "effective_date": doc_metadata.get("effective_date"),
                "clause_type": self._classify_clause(text),
                "risk_level": self._assess_risk(text)
            }
        }
    
    def _classify_clause(self, text: str) -> str:
        """
        Classify clause type (heuristic-based)
        """
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["must", "shall", "required"]):
            return "obligation"
        elif any(word in text_lower for word in ["may", "optional", "discretion"]):
            return "permission"
        elif any(word in text_lower for word in ["termination", "cancel", "cease"]):
            return "termination"
        elif any(word in text_lower for word in ["defined as", "means"]):
            return "definition"
        else:
            return "general"
    
    def _assess_risk(self, text: str) -> str:
        """
        Assess risk level of clause (heuristic-based)
        """
        high_risk_keywords = [
            "liability", "indemnify", "termination", 
            "breach", "penalty", "damages"
        ]
        
        if any(keyword in text.lower() for keyword in high_risk_keywords):
            return "high"
        else:
            return "medium"
```

***

## **5. Data Flow**

### **5.1 Ingestion Flow**

```
User Uploads Document
        ↓
┌───────────────────────┐
│  1. Validation        │
│  - Format check       │
│  - Size check         │
│  - Metadata check     │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  2. Storage           │
│  - Immutable store    │
│  - Generate doc_id    │
│  - Create audit log   │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  3. Normalization     │
│  - Extract text       │
│  - Detect sections    │
│  - Extract tables     │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  4. Chunking          │
│  - Split by clauses   │
│  - Add metadata       │
│  - Classify chunks    │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  5. Embedding         │
│  - Generate vectors   │
│  - Extract keywords   │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  6. Indexing          │
│  - Store in pgvector  │
│  - Create indexes     │
│  - Mark as ready      │
└───────────────────────┘
```

### **5.2 Query Flow**

```
User Submits Query
        ↓
┌───────────────────────┐
│  1. Query Processing  │
│  - Parse query        │
│  - Extract filters    │
│  - Validate context   │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  2. Metadata Filter   │
│  - Apply jurisdiction │
│  - Apply doc type     │
│  - Apply date range   │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  3. Hybrid Retrieval  │
│  - BM25 search        │
│  - Vector search      │
│  - Merge results      │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  4. Reranking         │
│  - Cross-encoder      │
│  - Confidence score   │
│  - Filter by threshold│
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  5. Evidence Assembly │
│  - Deduplicate        │
│  - Detect conflicts   │
│  - Build context      │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  6. Generation        │
│  - Call LLM (optional)│
│  - Format response    │
│  - Add citations      │
└───────┬───────────────┘
        ↓
┌───────────────────────┐
│  7. Response          │
│  - Return answer      │
│  - Return citations   │
│  - Log trace          │
└───────────────────────┘
```

***

## **6. Implementation Details**

### **6.1 Development Setup**

```bash
# 1. Clone repository
git clone https://github.com/Ad163/LegalRAG-System.git
cd LegalRAG-System

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
copy .env.example .env
# Edit .env with your configuration

# 5. Start PostgreSQL + pgvector
docker-compose up -d postgres

# 6. Run migrations
alembic upgrade head

# 7. Start API server
uvicorn api.main:app --reload
```

### **6.2 Database Schema**

```sql
-- Main chunks table
CREATE TABLE document_chunks (
    chunk_id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    embedding VECTOR(384),
    
    -- Source tracking
    source_doc TEXT NOT NULL,
    section TEXT,
    section_title TEXT,
    page INTEGER,
    chunk_index INTEGER,
    
    -- Metadata
    jurisdiction TEXT NOT NULL,
    document_type TEXT NOT NULL,
    effective_date DATE NOT NULL,
    clause_type TEXT,
    risk_level TEXT,
    
    -- Full metadata JSON
    metadata JSONB,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_embedding ON document_chunks 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_jurisdiction ON document_chunks(jurisdiction);
CREATE INDEX idx_doc_type ON document_chunks(document_type);
CREATE INDEX idx_effective_date ON document_chunks(effective_date);
CREATE INDEX idx_metadata ON document_chunks USING gin(metadata);

-- Query traces table
CREATE TABLE query_traces (
    query_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMP DEFAULT NOW(),
    
    -- User context
    user_id TEXT,
    tenant_id TEXT,
    
    -- Query details
    query_text TEXT NOT NULL,
    metadata_filters JSONB,
    
    -- Retrieval
    retrieved_chunk_ids TEXT[],
    retrieval_scores JSONB,
    confidence_scores JSONB,
    
    -- Generation
    llm_prompt TEXT,
    llm_response TEXT,
    llm_model TEXT,
    llm_temperature FLOAT,
    
    -- Output
    final_answer TEXT,
    citations JSONB,
    abstention BOOLEAN DEFAULT FALSE,
    abstention_reason TEXT,
    
    -- Performance
    retrieval_time_ms INTEGER,
    generation_time_ms INTEGER,
    total_time_ms INTEGER
);

CREATE INDEX idx_user_queries ON query_traces(user_id, timestamp DESC);
CREATE INDEX idx_tenant_queries ON query_traces(tenant_id, timestamp DESC);
```

***

## **7. Security & Compliance**

### **7.1 Data Protection**

- **At Rest**: PostgreSQL TDE, encrypted S3 buckets
- **In Transit**: TLS 1.3 only, no HTTP
- **Access Control**: Role-based access control (RBAC)
- **Audit Logging**: Every access logged with timestamp, user, action

### **7.2 Compliance Considerations**

- **GDPR**: Right to deletion, data portability, consent tracking
- **SOC 2**: Audit logs, access controls, encryption
- **HIPAA**: (If handling medical data) PHI protection, BAA requirements

### **7.3 Threat Model**

See `docs/threat-model.md` for full threat analysis.

**Key Threats**:
1. **Prompt Injection**: Mitigated by evidence-only generation
2. **Data Leakage**: Mitigated by tenant isolation
3. **Model Poisoning**: Mitigated by using pre-trained models only
4. **Citation Manipulation**: Mitigated by citation validation

***

## **8. Evaluation & Testing**

### **8.1 Test Suite Structure**

```
tests/
├── unit/
│   ├── test_chunking.py
│   ├── test_retrieval.py
│   ├── test_generation.py
│   └── test_citations.py
├── integration/
│   ├── test_end_to_end.py
│   ├── test_api.py
│   └── test_database.py
└── fixtures/
    ├── sample_contracts.pdf
    ├── test_queries.json
    └── gold_answers.json
```

### **8.2 Running Tests**

```bash
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/unit/ -v

# Integration tests
pytest tests/integration/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

***

## **9. Deployment**

### **9.1 Docker Deployment**

```bash
# Build image
docker build -t legalrag:latest .

# Run with docker-compose
docker-compose up -d

# Check logs
docker-compose logs -f api

# Scale API instances
docker-compose up -d --scale api=3
```

### **9.2 Production Checklist**

- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] SSL/TLS certificates installed
- [ ] Rate limiting enabled
- [ ] Monitoring/alerting configured
- [ ] Backup strategy implemented
- [ ] Load balancer configured
- [ ] API documentation published
- [ ] Incident response plan documented

***

## **10. API Reference**

See auto-generated docs at `/docs` (Swagger UI) or `/redoc` (ReDoc).

***

## **11. Operational Procedures**

### **11.1 Monitoring**

```python
# Health check
GET /health

# Metrics
GET /metrics
```

### **11.2 Backup & Recovery**

```bash
# Backup database
pg_dump legalrag > backup_$(date +%Y%m%d).sql

# Restore
psql legalrag < backup_20260128.sql
```

***

## **12. Troubleshooting**

### **12.1 Common Issues**

**Issue**: Slow retrieval  
**Solution**: Check index usage, increase `lists` parameter in ivfflat

**Issue**: Low retrieval precision  
**Solution**: Adjust chunk size, improve metadata filtering

**Issue**: High hallucination rate  
**Solution**: Lower LLM temperature, improve evidence assembly

***

## **13. Roadmap**

### **Phase 1: MVP (Weeks 1-4)**
- [x] System design
- [ ] Core ingestion pipeline
- [ ] Basic retrieval
- [ ] Evidence-only generation
- [ ] API endpoints

### **Phase 2: Production (Weeks 5-8)**
- [ ] Multi-jurisdiction support
- [ ] Advanced reranking
- [ ] Evaluation suite
- [ ] Performance optimization

### **Phase 3: Scale (Weeks 9-12)**
- [ ] Multi-tenant deployment
- [ ] Advanced monitoring
- [ ] Auto-scaling
- [ ] Customer portal

***

## **14. Appendices**

### **A. Glossary**

- **RAG**: Retrieval-Augmented Generation
- **BM25**: Best Matching 25 (keyword search algorithm)
- **pgvector**: PostgreSQL extension for vector similarity search
- **Chunking**: Splitting documents into searchable segments
- **Embedding**: Vector representation of text
- **Hallucination**: LLM generating facts not in evidence

### **B. References**

- [RAG Survey Paper](https://arxiv.org/abs/2312.10997)
- [pgvector Documentation](https://github.com/pgvector/pgvector)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

### **C. Contributing**

See `CONTRIBUTING.md` for contribution guidelines.

### **D. License**

MIT License - See `LICENSE` file.

