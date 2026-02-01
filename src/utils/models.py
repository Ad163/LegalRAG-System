"""
SQLAlchemy database models for LegalRAG system.
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Text, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid

from src.utils.database import Base


class DocumentChunk(Base):
    """
    Document chunks with embeddings and metadata.
    Core table for retrieval operations.
    """
    __tablename__ = "document_chunks"
    
    # Primary Key
    chunk_id = Column(String, primary_key=True, index=True)
    
    # Content
    text = Column(Text, nullable=False)
    embedding = Column(Vector(384), nullable=True)  # Dimension matches embedding model
    
    # Source Information
    source_doc = Column(String, nullable=False, index=True)
    section = Column(String, nullable=True)
    section_title = Column(String, nullable=True)
    page_number = Column(Integer, nullable=True)
    
    # Metadata for Filtering
    jurisdiction = Column(String, nullable=True, index=True)
    document_type = Column(String, nullable=True, index=True)
    clause_type = Column(String, nullable=True)
    risk_level = Column(String, nullable=True)
    effective_date = Column(DateTime, nullable=True, index=True)
    
    # BM25 Keywords
    bm25_keywords = Column(ARRAY(String), nullable=True)
    
    # Additional Metadata (JSON)
    meta_data = Column(JSONB, nullable=True)
    
    # Chunk Properties
    token_count = Column(Integer, nullable=True)
    char_count = Column(Integer, nullable=True)
    dependencies = Column(ARRAY(String), nullable=True)  # References to other sections
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Indexes defined at model level
    __table_args__ = (
        Index("idx_embedding_ivfflat", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100}, postgresql_ops={"embedding": "vector_cosine_ops"}),
        Index("idx_metadata_gin", "meta_data", postgresql_using="gin"),
        Index("idx_jurisdiction", "jurisdiction"),
        Index("idx_doc_type", "document_type"),
        Index("idx_effective_date", "effective_date"),
        Index("idx_source_doc", "source_doc"),
    )
    
    def __repr__(self):
        return f"<DocumentChunk(chunk_id={self.chunk_id}, source={self.source_doc})>"


class QueryTrace(Base):
    """
    Audit trail for all queries.
    Enables forensic analysis and debugging.
    """
    __tablename__ = "query_traces"
    
    # Primary Key
    query_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User Context
    user_id = Column(String, nullable=True, index=True)
    tenant_id = Column(String, nullable=True, index=True)
    session_id = Column(String, nullable=True)
    
    # Query Input
    query_text = Column(Text, nullable=False)
    metadata_filters = Column(JSONB, nullable=True)
    query_options = Column(JSONB, nullable=True)
    
    # Retrieval Results
    retrieved_chunk_ids = Column(ARRAY(String), nullable=True)
    retrieval_scores = Column(JSONB, nullable=True)  # {chunk_id: score}
    confidence_scores = Column(JSONB, nullable=True)  # {chunk_id: confidence}
    retrieval_method = Column(String, nullable=True)  # "hybrid", "vector", "keyword"
    
    # Generation (if LLM used)
    llm_prompt = Column(Text, nullable=True)
    llm_response = Column(Text, nullable=True)
    llm_model = Column(String, nullable=True)
    llm_temperature = Column(Float, nullable=True)
    llm_tokens_used = Column(Integer, nullable=True)
    
    # Output
    final_answer = Column(Text, nullable=True)
    citations = Column(JSONB, nullable=True)
    confidence = Column(String, nullable=True)  # "high", "medium", "low"
    
    # Abstention
    abstention = Column(Boolean, default=False)
    abstention_reason = Column(String, nullable=True)
    
    # Warnings & Flags
    warnings = Column(ARRAY(String), nullable=True)
    contradictions_detected = Column(Boolean, default=False)
    
    # Performance Metrics
    retrieval_time_ms = Column(Integer, nullable=True)
    generation_time_ms = Column(Integer, nullable=True)
    total_time_ms = Column(Integer, nullable=True)
    
    # Timestamps
    timestamp = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Indexes
    __table_args__ = (
        Index("idx_user_queries", "user_id", "timestamp"),
        Index("idx_tenant_queries", "tenant_id", "timestamp"),
        Index("idx_timestamp", "timestamp"),
    )
    
    def __repr__(self):
        return f"<QueryTrace(query_id={self.query_id}, user={self.user_id})>"


class Document(Base):
    """
    Metadata for uploaded documents.
    Tracks document lifecycle and processing status.
    """
    __tablename__ = "documents"
    
    # Primary Key
    doc_id = Column(String, primary_key=True, index=True)
    
    # File Information
    filename = Column(String, nullable=False)
    file_format = Column(String, nullable=False)  # "pdf", "docx", "txt"
    file_size_bytes = Column(Integer, nullable=False)
    file_hash = Column(String, nullable=False, unique=True)  # SHA-256
    storage_path = Column(String, nullable=False)
    
    # Document Metadata
    jurisdiction = Column(String, nullable=True, index=True)
    document_type = Column(String, nullable=True, index=True)
    effective_date = Column(DateTime, nullable=True)
    expiration_date = Column(DateTime, nullable=True)
    version = Column(String, nullable=True)
    
    # Processing Status
    status = Column(String, default="uploaded", nullable=False)  # uploaded, processing, completed, failed
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    processing_error = Column(Text, nullable=True)
    
    # Processing Results
    chunks_created = Column(Integer, default=0)
    total_pages = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    
    # Access Control
    tenant_id = Column(String, nullable=True, index=True)
    uploaded_by = Column(String, nullable=True)
    access_level = Column(String, default="private")  # private, team, public
    
    # Additional Metadata
    meta_data = Column(JSONB, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_tenant_docs", "tenant_id", "created_at"),
        Index("idx_status", "status"),
        Index("idx_file_hash", "file_hash"),
    )
    
    def __repr__(self):
        return f"<Document(doc_id={self.doc_id}, filename={self.filename})>"
