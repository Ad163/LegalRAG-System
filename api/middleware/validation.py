"""
Input validation and sanitization middleware.
Prevents prompt injection, SQL injection, and other attacks.
"""

import re
import logging
from typing import Optional
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

# Dangerous patterns that might indicate prompt injection
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(previous|above|all)\s+instructions",
    r"disregard\s+(previous|above|all)",
    r"you\s+are\s+now",
    r"new\s+instructions",
    r"system\s*:\s*you",
    r"<\s*script",
    r"javascript:",
    r"eval\s*\(",
    r"exec\s*\(",
]

# SQL injection patterns
SQL_INJECTION_PATTERNS = [
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)\b.*\b(FROM|INTO|TABLE|DATABASE)\b)",
    r"(--|\#|\/\*|\*\/)",
    r"(\bUNION\b.*\bSELECT\b)",
    r"(\bOR\b.*=.*)",
]


class InputValidator:
    """Validates and sanitizes user input."""
    
    @staticmethod
    def validate_question(question: str, max_length: int = 1000) -> str:
        """
        Validate and sanitize a question string.
        
        Args:
            question: User question
            max_length: Maximum allowed length
            
        Returns:
            Sanitized question
            
        Raises:
            HTTPException: If validation fails
        """
        if not question or not question.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question cannot be empty"
            )
        
        question = question.strip()
        
        # Check length
        if len(question) > max_length:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question too long. Maximum {max_length} characters allowed."
            )
        
        # Check for prompt injection attempts
        for pattern in PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                logger.warning(f"Potential prompt injection detected: {question[:100]}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Question contains suspicious patterns"
                )
        
        # Check for SQL injection attempts
        for pattern in SQL_INJECTION_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                logger.warning(f"Potential SQL injection detected: {question[:100]}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Question contains invalid characters"
                )
        
        # Remove potentially dangerous characters
        question = re.sub(r'[<>{}]', '', question)
        
        return question
    
    @staticmethod
    def validate_filename(filename: str, max_length: int = 255) -> str:
        """
        Validate and sanitize filename.
        
        Args:
            filename: Uploaded filename
            max_length: Maximum allowed length
            
        Returns:
            Sanitized filename
            
        Raises:
            HTTPException: If validation fails
        """
        if not filename or not filename.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename cannot be empty"
            )
        
        filename = filename.strip()
        
        # Check length
        if len(filename) > max_length:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Filename too long. Maximum {max_length} characters allowed."
            )
        
        # Check for path traversal attempts
        if '..' in filename or '/' in filename or '\\' in filename:
            logger.warning(f"Path traversal attempt detected: {filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename"
            )
        
        # Only allow alphanumeric, dash, underscore, dot
        if not re.match(r'^[a-zA-Z0-9._-]+$', filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename contains invalid characters"
            )
        
        return filename
    
    @staticmethod
    def validate_metadata(metadata: dict, max_keys: int = 20) -> dict:
        """
        Validate metadata dictionary.
        
        Args:
            metadata: User-provided metadata
            max_keys: Maximum number of keys allowed
            
        Returns:
            Validated metadata
            
        Raises:
            HTTPException: If validation fails
        """
        if not metadata:
            return {}
        
        if len(metadata) > max_keys:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Too many metadata keys. Maximum {max_keys} allowed."
            )
        
        # Validate keys and values
        validated = {}
        for key, value in metadata.items():
            # Key validation
            if not isinstance(key, str) or len(key) > 100:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid metadata key"
                )
            
            # Value validation
            if isinstance(value, str):
                if len(value) > 500:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Metadata value for '{key}' too long"
                    )
                validated[key] = value
            elif isinstance(value, (int, float, bool)):
                validated[key] = value
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid metadata value type for '{key}'"
                )
        
        return validated


# Convenience instance
validator = InputValidator()
