# Document Ingestion Module 
"""
Handle document upload, validation, and initial processing.
Supports PDF, DOCX, and TXT formats with comprehensive validation.
Includes text extraction and chunking integration.
"""

from typing import BinaryIO, Dict, Optional, Tuple, List
from datetime import datetime
import hashlib
import logging
from pathlib import Path
import aiofiles
import os
import io

# Document processing
import PyPDF2
from docx import Document as DocxDocument

from src.utils.file_validation import FileValidator, sanitize_filename
from src.utils.models import Document, DocumentChunk
from src.utils.database import get_db_session
from src.chunking.chunker import LegalChunker
from src.generation.embedder import get_embedding_generator
from sqlalchemy import select

logger = logging.getLogger(__name__)


class DocumentIngestion:
    """
    Handle document upload, validation, and storage.
    """
    
    ALLOWED_FORMATS = [".pdf", ".docx", ".txt"]
    MAX_FILE_SIZE_MB = 50
    
    def __init__(self, storage_path: str = "data/raw", auto_chunk: bool = True, auto_embed: bool = True):
        """
        Initialize document ingestion.
        
        Args:
            storage_path: Base path for storing uploaded documents
            auto_chunk: Whether to automatically chunk documents after upload
            auto_embed: Whether to automatically generate embeddings for chunks
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.auto_chunk = auto_chunk
        self.auto_embed = auto_embed
        self.chunker = LegalChunker(min_chunk_size=100, max_chunk_size=512)
        self.embedder = get_embedding_generator() if auto_embed else None
        logger.info(f"Document ingestion initialized with storage path: {self.storage_path}, auto_chunk: {auto_chunk}, auto_embed: {auto_embed}")
    
    async def ingest_document(
        self, 
        filename: str,
        file_content: bytes,
        metadata: Dict
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Ingest a document: validate, store, and create database record.
        
        Args:
            filename: Original filename
            file_content: Complete file content
            metadata: Document metadata (jurisdiction, document_type, etc.)
            
        Returns:
            Tuple of (success, error_message, doc_id)
        """
        try:
            # 1. Validate file
            logger.info(f"Validating file: {filename}")
            is_valid, error, file_metadata = FileValidator.validate_file(filename, file_content)
            
            if not is_valid:
                logger.error(f"File validation failed: {error}")
                return False, error, None
            
            # 2. Check for duplicate (same hash)
            file_hash = file_metadata['file_hash']
            logger.info(f"Checking for duplicate file (hash: {file_hash[:16]}...)")
            
            async with get_db_session() as session:
                result = await session.execute(
                    select(Document).where(Document.file_hash == file_hash)
                )
                existing_doc = result.scalar_one_or_none()
                
                if existing_doc:
                    logger.warning(f"Duplicate file detected: {existing_doc.doc_id}")
                    return False, f"Document already exists with ID: {existing_doc.doc_id}", existing_doc.doc_id
            
            # 3. Generate document ID
            doc_id = self._generate_doc_id(metadata, file_hash)
            logger.info(f"Generated document ID: {doc_id}")
            
            # 4. Store file
            logger.info(f"Storing file to disk...")
            storage_location = await self._store_file(doc_id, filename, file_content)
            logger.info(f"File stored at: {storage_location}")
            
            # 5. Create database record
            logger.info(f"Creating database record...")
            await self._create_document_record(
                doc_id=doc_id,
                filename=filename,
                file_metadata=file_metadata,
                metadata=metadata,
                storage_path=storage_location
            )
            logger.info(f"Document ingestion complete: {doc_id}")
            
            # 6. Auto-chunk if enabled
            if self.auto_chunk:
                logger.info(f"Auto-chunking enabled, processing document...")
                try:
                    await self.chunk_document(doc_id, file_content, metadata)
                except Exception as e:
                    logger.error(f"Auto-chunking failed: {e}")
                    await self.update_processing_status(doc_id, 'failed', error=str(e))
            
            return True, None, doc_id
            
        except Exception as e:
            logger.exception(f"Document ingestion failed: {e}")
            return False, f"Internal error: {str(e)}", None
    
    def _generate_doc_id(self, metadata: Dict, file_hash: str) -> str:
        """
        Generate unique document ID.
        
        Format: {jurisdiction}_{doc_type}_{date}_{hash_prefix}
        Example: US-CA_contract_20260128_a1b2c3d4
        
        Args:
            metadata: Document metadata
            file_hash: SHA-256 hash of file content
            
        Returns:
            Document ID string
        """
        jurisdiction = metadata.get('jurisdiction', 'UNKNOWN').replace('/', '-')
        doc_type = metadata.get('document_type', 'general').replace('/', '-')
        date_str = datetime.now().strftime('%Y%m%d')
        hash_prefix = file_hash[:8]
        
        doc_id = f"{jurisdiction}_{doc_type}_{date_str}_{hash_prefix}"
        
        return doc_id
    
    async def _store_file(
        self, 
        doc_id: str, 
        filename: str, 
        file_content: bytes
    ) -> str:
        """
        Store file to disk.
        
        Args:
            doc_id: Document ID
            filename: Original filename
            file_content: File content
            
        Returns:
            Storage path (relative)
        """
        # Sanitize filename
        safe_filename = sanitize_filename(filename)
        
        # Create subdirectory based on date
        date_dir = datetime.now().strftime('%Y/%m/%d')
        full_dir = self.storage_path / date_dir
        full_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate storage filename: {doc_id}_{original_name}
        extension = Path(safe_filename).suffix
        storage_filename = f"{doc_id}{extension}"
        storage_path = full_dir / storage_filename
        
        # Write file asynchronously
        async with aiofiles.open(storage_path, 'wb') as f:
            await f.write(file_content)
        
        # Return relative path
        relative_path = str(storage_path.relative_to(self.storage_path.parent))
        return relative_path
    
    async def _create_document_record(
        self,
        doc_id: str,
        filename: str,
        file_metadata: Dict,
        metadata: Dict,
        storage_path: str
    ):
        """
        Create database record for document.
        
        Args:
            doc_id: Document ID
            filename: Original filename
            file_metadata: File validation metadata
            metadata: User-provided metadata
            storage_path: Path where file is stored
        """
        # Parse effective_date if provided
        effective_date = None
        if 'effective_date' in metadata:
            try:
                effective_date = datetime.fromisoformat(metadata['effective_date'])
            except (ValueError, TypeError):
                logger.warning(f"Invalid effective_date format: {metadata.get('effective_date')}")
        
        # Parse expiration_date if provided
        expiration_date = None
        if 'expiration_date' in metadata:
            try:
                expiration_date = datetime.fromisoformat(metadata['expiration_date'])
            except (ValueError, TypeError):
                logger.warning(f"Invalid expiration_date format: {metadata.get('expiration_date')}")
        
        # Create document record
        document = Document(
            doc_id=doc_id,
            filename=filename,
            file_format=file_metadata['extension'].lstrip('.'),
            file_size_bytes=file_metadata['file_size'],
            file_hash=file_metadata['file_hash'],
            storage_path=storage_path,
            
            # Metadata
            jurisdiction=metadata.get('jurisdiction'),
            document_type=metadata.get('document_type'),
            effective_date=effective_date,
            expiration_date=expiration_date,
            version=metadata.get('version'),
            
            # Processing status
            status='uploaded',
            
            # Access control
            tenant_id=metadata.get('tenant_id'),
            uploaded_by=metadata.get('uploaded_by'),
            access_level=metadata.get('access_level', 'private'),
            
            # Additional metadata
            meta_data=metadata
        )
        
        # Save to database
        async with get_db_session() as session:
            session.add(document)
            await session.commit()
            logger.info(f"Document record created: {doc_id}")
    
    async def get_document_status(self, doc_id: str) -> Optional[Dict]:
        """
        Get document processing status.
        
        Args:
            doc_id: Document ID
            
        Returns:
            Document status information or None if not found
        """
        async with get_db_session() as session:
            result = await session.execute(
                select(Document).where(Document.doc_id == doc_id)
            )
            document = result.scalar_one_or_none()
            
            if not document:
                return None
            
            return {
                'doc_id': document.doc_id,
                'filename': document.filename,
                'status': document.status,
                'chunks_created': document.chunks_created,
                'processing_started_at': document.processing_started_at,
                'processing_completed_at': document.processing_completed_at,
                'processing_error': document.processing_error,
                'created_at': document.created_at,
            }
    
    async def update_processing_status(
        self,
        doc_id: str,
        status: str,
        chunks_created: Optional[int] = None,
        error: Optional[str] = None
    ):
        """
        Update document processing status.
        
        Args:
            doc_id: Document ID
            status: New status (processing, completed, failed)
            chunks_created: Number of chunks created (if completed)
            error: Error message (if failed)
        """
        async with get_db_session() as session:
            result = await session.execute(
                select(Document).where(Document.doc_id == doc_id)
            )
            document = result.scalar_one_or_none()
            
            if not document:
                logger.error(f"Document not found: {doc_id}")
                return
            
            document.status = status
            
            if status == 'processing':
                document.processing_started_at = datetime.now()
            elif status in ['completed', 'failed']:
                document.processing_completed_at = datetime.now()
            
            if chunks_created is not None:
                document.chunks_created = chunks_created
            
            if error:
                document.processing_error = error
            
            await session.commit()
            logger.info(f"Document status updated: {doc_id} -> {status}")
    
    def _extract_text(self, file_content: bytes, file_extension: str) -> str:
        """
        Extract text from document based on file type.
        
        Args:
            file_content: File bytes
            file_extension: File extension (.pdf, .docx, .txt)
            
        Returns:
            Extracted text
        """
        if file_extension == '.txt':
            # Plain text - decode directly
            return file_content.decode('utf-8', errors='ignore')
        
        elif file_extension == '.pdf':
            # Extract from PDF
            text_parts = []
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
            
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            return '\n\n'.join(text_parts)
        
        elif file_extension == '.docx':
            # Extract from DOCX
            doc = DocxDocument(io.BytesIO(file_content))
            text_parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
            return '\n\n'.join(text_parts)
        
        else:
            raise ValueError(f"Unsupported file extension: {file_extension}")
    
    async def chunk_document(
        self, 
        doc_id: str, 
        file_content: bytes,
        metadata: Dict
    ) -> List[DocumentChunk]:
        """
        Extract text and chunk document.
        
        Args:
            doc_id: Document ID
            file_content: File bytes
            metadata: Document metadata
            
        Returns:
            List of created chunk records
        """
        try:
            # Update status to processing
            await self.update_processing_status(doc_id, 'processing')
            
            # Get document info
            async with get_db_session() as session:
                result = await session.execute(
                    select(Document).where(Document.doc_id == doc_id)
                )
                document = result.scalar_one_or_none()
                
                if not document:
                    raise ValueError(f"Document not found: {doc_id}")
                
                file_extension = f".{document.file_format}"
            
            # Extract text
            logger.info(f"Extracting text from {doc_id} ({file_extension})")
            text = self._extract_text(file_content, file_extension)
            
            if not text.strip():
                raise ValueError("No text could be extracted from document")
            
            logger.info(f"Extracted {len(text)} characters from {doc_id}")
            
            # Chunk the text
            logger.info(f"Chunking document {doc_id}...")
            chunks = self.chunker.chunk_document(text, metadata)
            
            logger.info(f"Created {len(chunks)} chunks for {doc_id}")
            
            # Save chunks to database
            chunk_records = []
            async with get_db_session() as session:
                for i, chunk in enumerate(chunks, 1):
                    # Generate chunk_id
                    chunk_id = f"{doc_id}_chunk_{i}"
                    
                    chunk_record = DocumentChunk(
                        chunk_id=chunk_id,
                        text=chunk.text,
                        source_doc=doc_id,
                        section=chunk.section,
                        section_title=chunk.section_title,
                        clause_type=chunk.chunk_type,
                        dependencies=chunk.dependencies,
                        meta_data={
                            'chunk_index': i,
                            'parent_section': chunk.parent_section,
                            **chunk.metadata
                        },
                        char_count=len(chunk.text)
                    )
                    session.add(chunk_record)
                    chunk_records.append(chunk_record)
                
                await session.commit()
                logger.info(f"Saved {len(chunk_records)} chunks to database")
            
            # Generate embeddings if auto_embed is enabled
            if self.auto_embed and self.embedder:
                logger.info(f"Generating embeddings for {len(chunks)} chunks...")
                await self._generate_embeddings(doc_id, chunk_records)
            
            # Update document status
            await self.update_processing_status(doc_id, 'completed', chunks_created=len(chunks))
            
            return chunk_records
            
        except Exception as e:
            logger.exception(f"Chunking failed for {doc_id}: {e}")
            await self.update_processing_status(doc_id, 'failed', error=str(e))
            raise
    
    async def _generate_embeddings(
        self,
        doc_id: str,
        chunk_records: List[DocumentChunk]
    ):
        """
        Generate embeddings for chunks and update database.
        
        Args:
            doc_id: Document ID
            chunk_records: List of DocumentChunk records
        """
        try:
            # Extract texts from chunks
            texts = [chunk.text for chunk in chunk_records]
            
            # Generate embeddings in batch
            logger.info(f"Generating embeddings for {len(texts)} chunks (batch processing)...")
            embeddings = self.embedder.generate_embeddings_batch(
                texts,
                batch_size=32,
                show_progress=False
            )
            
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # Update chunks with embeddings
            async with get_db_session() as session:
                for chunk_record, embedding in zip(chunk_records, embeddings):
                    # Refresh the chunk record in this session
                    result = await session.execute(
                        select(DocumentChunk).where(
                            DocumentChunk.chunk_id == chunk_record.chunk_id
                        )
                    )
                    db_chunk = result.scalar_one_or_none()
                    
                    if db_chunk:
                        # Convert numpy array to list for pgvector
                        db_chunk.embedding = embedding.tolist()
                
                await session.commit()
                logger.info(f"Updated {len(chunk_records)} chunks with embeddings")
                
        except Exception as e:
            logger.error(f"Embedding generation failed for {doc_id}: {e}")
            # Don't raise - embeddings are optional enhancement
            # Document is still usable without embeddings
