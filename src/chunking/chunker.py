# Semantic Chunking Module 
"""
Legal-domain semantic chunking engine.
Preserves legal document structure and maintains contextual integrity.

Supports:
- Contracts: Clause-based chunking with hierarchy
- Court Cases: Opinion-based chunking with citations
- Statutes: Section/subsection hierarchical chunking
"""

from typing import List, Dict, Optional, Tuple
import re
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class DocumentType(Enum):
    """Legal document types."""
    CONTRACT = "contract"
    CASE = "case"
    STATUTE = "statute"
    UNKNOWN = "unknown"


@dataclass
class Chunk:
    """Represents a single chunk of text with metadata."""
    text: str
    chunk_type: str  # e.g., "clause", "section", "opinion"
    section: Optional[str] = None
    section_title: Optional[str] = None
    parent_section: Optional[str] = None
    dependencies: Optional[List[str]] = None
    metadata: Optional[Dict] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.metadata is None:
            self.metadata = {}


class DocumentTypeDetector:
    """Detects legal document type based on structure and content."""
    
    # Patterns for document type detection
    CONTRACT_PATTERNS = [
        r'(?i)agreement',
        r'(?i)this\s+(?:employment|service|license|lease|purchase)\s+agreement',
        r'(?i)parties?\s+(?:hereby\s+)?agree',
        r'(?i)in\s+witness\s+whereof',
        r'(?i)whereas,',
    ]
    
    CASE_PATTERNS = [
        r'(?i)(?:plaintiff|defendant|appellant|appellee)',
        r'(?i)court\s+of\s+appeal',
        r'(?i)supreme\s+court',
        r'(?i)opinion\s+by',
        r'(?i)holding:',
        r'(?i)we\s+(?:hold|affirm|reverse|remand)',
    ]
    
    STATUTE_PATTERNS = [
        r'(?i)(?:title|chapter|article|section)\s+\d+',
        r'§\s*\d+',
        r'(?i)code\s+section',
        r'(?i)amended\s+by',
        r'(?i)effective\s+date',
    ]
    
    @classmethod
    def detect_type(cls, text: str) -> DocumentType:
        """
        Detect document type from text content.
        
        Args:
            text: Document text
            
        Returns:
            DocumentType enum
        """
        text_sample = text[:5000]  # Check first 5000 chars
        
        contract_score = sum(1 for pattern in cls.CONTRACT_PATTERNS if re.search(pattern, text_sample))
        case_score = sum(1 for pattern in cls.CASE_PATTERNS if re.search(pattern, text_sample))
        statute_score = sum(1 for pattern in cls.STATUTE_PATTERNS if re.search(pattern, text_sample))
        
        scores = {
            DocumentType.CONTRACT: contract_score,
            DocumentType.CASE: case_score,
            DocumentType.STATUTE: statute_score
        }
        
        max_score = max(scores.values())
        
        if max_score == 0:
            logger.warning("Could not determine document type, defaulting to UNKNOWN")
            return DocumentType.UNKNOWN
        
        detected_type = max(scores, key=scores.get)
        logger.info(f"Detected document type: {detected_type.value} (score: {max_score})")
        
        return detected_type


class ContractChunker:
    """
    Chunks contracts based on clause structure.
    Preserves numbered sections and sub-clauses.
    """
    
    # Patterns for section detection
    SECTION_PATTERN = re.compile(
        r'^(\d+\.[\d\.]*)\s+([A-Z][^\n]+)',  # e.g., "1. TITLE" or "1.1 Subtitle"
        re.MULTILINE
    )
    
    SUBSECTION_PATTERN = re.compile(
        r'^\s*\(([a-z]|\d+)\)\s+',  # e.g., "(a)" or "(1)"
        re.MULTILINE
    )
    
    def __init__(self, min_chunk_size: int = 100, max_chunk_size: int = 512):
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
    
    def chunk(self, text: str, metadata: Dict) -> List[Chunk]:
        """
        Chunk contract text by clauses.
        
        Args:
            text: Contract text
            metadata: Document metadata
            
        Returns:
            List of Chunk objects
        """
        chunks = []
        
        # Find all sections
        sections = list(self.SECTION_PATTERN.finditer(text))
        
        if not sections:
            logger.warning("No structured sections found, using paragraph-based chunking")
            return self._fallback_chunk(text, metadata)
        
        for i, match in enumerate(sections):
            section_num = match.group(1)
            section_title = match.group(2).strip()
            start_pos = match.start()
            
            # Find end position (start of next section or end of document)
            if i + 1 < len(sections):
                end_pos = sections[i + 1].start()
            else:
                end_pos = len(text)
            
            section_text = text[start_pos:end_pos].strip()
            
            # Check if section is too large and needs sub-chunking
            if len(section_text) > self.max_chunk_size:
                sub_chunks = self._chunk_large_section(
                    section_text, section_num, section_title, metadata
                )
                chunks.extend(sub_chunks)
            else:
                chunk = Chunk(
                    text=section_text,
                    chunk_type="clause",
                    section=section_num,
                    section_title=section_title,
                    metadata={
                        **metadata,
                        'section_number': section_num,
                        'section_title': section_title
                    }
                )
                chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} contract chunks")
        return chunks
    
    def _chunk_large_section(
        self, 
        text: str, 
        section_num: str, 
        section_title: str, 
        metadata: Dict
    ) -> List[Chunk]:
        """Split large sections into sub-chunks."""
        chunks = []
        
        # Try to split by subsections
        subsections = list(self.SUBSECTION_PATTERN.finditer(text))
        
        if subsections:
            for i, match in enumerate(subsections):
                subsection_id = match.group(1)
                start_pos = match.start()
                
                if i + 1 < len(subsections):
                    end_pos = subsections[i + 1].start()
                else:
                    end_pos = len(text)
                
                subsection_text = text[start_pos:end_pos].strip()
                
                chunk = Chunk(
                    text=subsection_text,
                    chunk_type="subclause",
                    section=f"{section_num}({subsection_id})",
                    section_title=section_title,
                    parent_section=section_num,
                    metadata={
                        **metadata,
                        'section_number': section_num,
                        'subsection': subsection_id
                    }
                )
                chunks.append(chunk)
        else:
            # Fallback: split by paragraphs
            paragraphs = text.split('\n\n')
            for j, para in enumerate(paragraphs, 1):
                if len(para.strip()) >= self.min_chunk_size:
                    chunk = Chunk(
                        text=para.strip(),
                        chunk_type="clause_paragraph",
                        section=f"{section_num}.{j}",
                        section_title=section_title,
                        parent_section=section_num,
                        metadata={**metadata, 'paragraph': j}
                    )
                    chunks.append(chunk)
        
        return chunks
    
    def _fallback_chunk(self, text: str, metadata: Dict) -> List[Chunk]:
        """Fallback chunking when no structure is detected."""
        chunks = []
        paragraphs = text.split('\n\n')
        
        for i, para in enumerate(paragraphs, 1):
            if len(para.strip()) >= self.min_chunk_size:
                chunk = Chunk(
                    text=para.strip(),
                    chunk_type="paragraph",
                    section=str(i),
                    metadata=metadata
                )
                chunks.append(chunk)
        
        return chunks


class LegalChunker:
    """
    Main chunking orchestrator.
    Routes documents to appropriate chunking strategy based on type.
    """
    
    def __init__(self, min_chunk_size: int = 100, max_chunk_size: int = 512):
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        
        # Initialize chunkers
        self.contract_chunker = ContractChunker(min_chunk_size, max_chunk_size)
        # TODO: Add case_chunker and statute_chunker
    
    def chunk_document(
        self, 
        text: str, 
        metadata: Optional[Dict] = None,
        document_type: Optional[DocumentType] = None
    ) -> List[Chunk]:
        """
        Chunk a legal document using appropriate strategy.
        
        Args:
            text: Document text
            metadata: Document metadata
            document_type: Optional document type (will auto-detect if not provided)
            
        Returns:
            List of Chunk objects
        """
        if metadata is None:
            metadata = {}
        
        # Detect document type if not provided
        if document_type is None:
            document_type = DocumentTypeDetector.detect_type(text)
        
        metadata['detected_type'] = document_type.value
        
        # Route to appropriate chunker
        if document_type == DocumentType.CONTRACT:
            return self.contract_chunker.chunk(text, metadata)
        elif document_type == DocumentType.CASE:
            # TODO: Implement case chunker
            logger.warning("Case chunking not yet implemented, using fallback")
            return self.contract_chunker._fallback_chunk(text, metadata)
        elif document_type == DocumentType.STATUTE:
            # TODO: Implement statute chunker
            logger.warning("Statute chunking not yet implemented, using fallback")
            return self.contract_chunker._fallback_chunk(text, metadata)
        else:
            logger.warning("Unknown document type, using fallback chunking")
            return self.contract_chunker._fallback_chunk(text, metadata)
