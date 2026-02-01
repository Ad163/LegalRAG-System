"""
File validation utilities for document ingestion.
Supports PDF, DOCX, and TXT formats.
"""

import os
import hashlib
import magic
from typing import Tuple, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class FileValidator:
    """Validates uploaded files for format, size, and content."""
    
    # Supported file formats
    ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt'}
    
    # MIME types for validation
    ALLOWED_MIME_TYPES = {
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain',
        'application/octet-stream',  # Sometimes PDFs/DOCX are detected as this
    }
    
    # File size limits
    MAX_FILE_SIZE_MB = 50
    MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
    MIN_FILE_SIZE_BYTES = 10  # At least 10 bytes
    
    @staticmethod
    def validate_extension(filename: str) -> Tuple[bool, Optional[str]]:
        """
        Validate file extension.
        
        Args:
            filename: Name of the file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        ext = Path(filename).suffix.lower()
        
        if not ext:
            return False, "File has no extension"
        
        if ext not in FileValidator.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file type: {ext}. Allowed: {', '.join(FileValidator.ALLOWED_EXTENSIONS)}"
        
        return True, None
    
    @staticmethod
    def validate_file_size(file_size: int) -> Tuple[bool, Optional[str]]:
        """
        Validate file size is within acceptable limits.
        
        Args:
            file_size: Size of file in bytes
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if file_size < FileValidator.MIN_FILE_SIZE_BYTES:
            return False, f"File is too small (minimum {FileValidator.MIN_FILE_SIZE_BYTES} bytes)"
        
        if file_size > FileValidator.MAX_FILE_SIZE_BYTES:
            return False, f"File is too large (maximum {FileValidator.MAX_FILE_SIZE_MB}MB)"
        
        return True, None
    
    @staticmethod
    def detect_mime_type(file_content: bytes) -> str:
        """
        Detect MIME type from file content.
        
        Args:
            file_content: First few bytes of the file
            
        Returns:
            MIME type string
        """
        try:
            mime = magic.Magic(mime=True)
            return mime.from_buffer(file_content)
        except Exception as e:
            logger.warning(f"Failed to detect MIME type: {e}")
            return "application/octet-stream"
    
    @staticmethod
    def validate_mime_type(file_content: bytes, expected_extension: str) -> Tuple[bool, Optional[str]]:
        """
        Validate MIME type matches expected file extension.
        
        Args:
            file_content: File content bytes
            expected_extension: Expected file extension (e.g., '.pdf')
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        mime_type = FileValidator.detect_mime_type(file_content)
        
        # Extension-specific validation
        if expected_extension == '.pdf':
            if not (mime_type == 'application/pdf' or file_content.startswith(b'%PDF')):
                return False, f"File claims to be PDF but MIME type is {mime_type}"
        
        elif expected_extension == '.docx':
            # DOCX files are ZIP archives
            if not (mime_type in ['application/zip', 
                                  'application/vnd.openxmlformats-officedocument.wordprocessingml.document'] or 
                    file_content.startswith(b'PK')):
                return False, f"File claims to be DOCX but MIME type is {mime_type}"
        
        elif expected_extension == '.txt':
            if not mime_type.startswith('text/'):
                # Be lenient with text files
                logger.warning(f"Text file has unexpected MIME type: {mime_type}")
        
        return True, None
    
    @staticmethod
    def compute_file_hash(file_content: bytes) -> str:
        """
        Compute SHA-256 hash of file content.
        
        Args:
            file_content: Complete file content
            
        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(file_content).hexdigest()
    
    @staticmethod
    def validate_file(
        filename: str,
        file_content: bytes
    ) -> Tuple[bool, Optional[str], dict]:
        """
        Comprehensive file validation.
        
        Args:
            filename: Name of the file
            file_content: Complete file content
            
        Returns:
            Tuple of (is_valid, error_message, metadata)
        """
        metadata = {}
        
        # 1. Validate extension
        is_valid, error = FileValidator.validate_extension(filename)
        if not is_valid:
            return False, error, metadata
        
        extension = Path(filename).suffix.lower()
        metadata['extension'] = extension
        
        # 2. Validate file size
        file_size = len(file_content)
        is_valid, error = FileValidator.validate_file_size(file_size)
        if not is_valid:
            return False, error, metadata
        
        metadata['file_size'] = file_size
        
        # 3. Validate MIME type
        is_valid, error = FileValidator.validate_mime_type(file_content, extension)
        if not is_valid:
            return False, error, metadata
        
        mime_type = FileValidator.detect_mime_type(file_content)
        metadata['mime_type'] = mime_type
        
        # 4. Compute file hash
        file_hash = FileValidator.compute_file_hash(file_content)
        metadata['file_hash'] = file_hash
        
        logger.info(f"File validation successful: {filename} ({file_size} bytes, {mime_type})")
        
        return True, None, metadata


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal and other attacks.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Get just the filename, no path components
    filename = os.path.basename(filename)
    
    # Remove dangerous characters
    dangerous_chars = ['/', '\\', '..', '\x00']
    for char in dangerous_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    max_length = 255
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        filename = name[:max_length - len(ext)] + ext
    
    return filename
