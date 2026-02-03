"""
Structured logging setup with JSON formatting.
Production-ready logging for monitoring and debugging.
"""

import logging
import sys
import structlog
from datetime import datetime
from typing import Any, Dict
from pathlib import Path


def setup_structured_logging(log_level: str = "INFO", log_file: str = "logs/api.log"):
    """
    Configure structured logging with JSON output.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file
    """
    # Create logs directory
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(log_level)),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper())
    )
    
    # Also log to file
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(getattr(logging, log_level.upper()))
    logging.getLogger().addHandler(file_handler)
    
    logger = structlog.get_logger()
    logger.info("structured_logging_initialized", log_level=log_level, log_file=log_file)


def get_logger(name: str = None):
    """Get structured logger instance."""
    return structlog.get_logger(name)


class RequestLogger:
    """Logger for API requests with context."""
    
    @staticmethod
    def log_request(
        endpoint: str,
        method: str,
        user_id: str,
        duration_ms: float,
        status_code: int,
        **extra_context
    ):
        """
        Log API request with structured data.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            user_id: User identifier
            duration_ms: Request duration in milliseconds
            status_code: HTTP status code
            **extra_context: Additional context to log
        """
        logger = get_logger("api.request")
        
        log_data = {
            "endpoint": endpoint,
            "method": method,
            "user_id": user_id,
            "duration_ms": round(duration_ms, 2),
            "status_code": status_code,
            "timestamp": datetime.now().isoformat(),
            **extra_context
        }
        
        if status_code >= 500:
            logger.error("request_error", **log_data)
        elif status_code >= 400:
            logger.warning("request_failed", **log_data)
        else:
            logger.info("request_success", **log_data)
    
    @staticmethod
    def log_error(
        error_type: str,
        error_message: str,
        endpoint: str = None,
        user_id: str = None,
        **extra_context
    ):
        """
        Log error with structured data.
        
        Args:
            error_type: Type of error
            error_message: Error message
            endpoint: API endpoint where error occurred
            user_id: User identifier
            **extra_context: Additional context
        """
        logger = get_logger("api.error")
        
        logger.error(
            "application_error",
            error_type=error_type,
            error_message=error_message,
            endpoint=endpoint,
            user_id=user_id,
            timestamp=datetime.now().isoformat(),
            **extra_context
        )
    
    @staticmethod
    def log_security_event(
        event_type: str,
        user_id: str = None,
        ip_address: str = None,
        details: str = None,
        severity: str = "warning"
    ):
        """
        Log security-related events.
        
        Args:
            event_type: Type of security event
            user_id: User identifier
            ip_address: IP address
            details: Event details
            severity: Severity level (info, warning, error, critical)
        """
        logger = get_logger("api.security")
        
        log_method = getattr(logger, severity, logger.warning)
        log_method(
            "security_event",
            event_type=event_type,
            user_id=user_id,
            ip_address=ip_address,
            details=details,
            timestamp=datetime.now().isoformat()
        )


# Global request logger
request_logger = RequestLogger()
