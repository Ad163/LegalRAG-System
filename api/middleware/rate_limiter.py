"""
Rate limiting middleware using slowapi.
Protects against abuse and DoS attacks.
"""

import logging
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from typing import Callable

from src.utils.config import settings

logger = logging.getLogger(__name__)


def get_user_identifier(request: Request) -> str:
    """
    Get identifier for rate limiting.
    Uses API key if present, otherwise IP address.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User identifier string
    """
    # Try to get API key from header
    api_key = request.headers.get("X-API-Key")
    if api_key:
        # Use API key as identifier (more accurate than IP)
        return f"apikey:{api_key}"
    
    # Try to get user from JWT (if authenticated)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        # Extract user ID from token (simplified)
        return f"token:{auth_header[7:20]}"
    
    # Fall back to IP address
    return get_remote_address(request)


# Create limiter instance
limiter = Limiter(
    key_func=get_user_identifier,
    default_limits=[f"{settings.rate_limit_per_minute}/minute"],
    storage_uri="memory://",  # Use Redis for production: "redis://localhost:6379"
    strategy="fixed-window",
    headers_enabled=True,
)


def get_rate_limit_handler() -> Callable:
    """Get rate limit exceeded handler."""
    return _rate_limit_exceeded_handler


# Custom rate limit decorators for different endpoints
def rate_limit_strict(func):
    """Strict rate limit for expensive operations (e.g., document upload)."""
    return limiter.limit("5/minute")(func)


def rate_limit_moderate(func):
    """Moderate rate limit for standard operations (e.g., query)."""
    return limiter.limit(f"{settings.rate_limit_per_minute}/minute")(func)


def rate_limit_relaxed(func):
    """Relaxed rate limit for lightweight operations (e.g., health check)."""
    return limiter.limit("100/minute")(func)
