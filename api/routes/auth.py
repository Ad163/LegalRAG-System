"""
Authentication endpoints for token generation.
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Request, Depends
from starlette.responses import Response
from pydantic import BaseModel
from datetime import timedelta

from api.middleware.auth import create_access_token, verify_password, get_current_user, AuthUser
from api.middleware.rate_limiter_v2 import rate_limiter
from api.middleware.logging_config import request_logger

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    """Login request schema."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class APIKeyRequest(BaseModel):
    """API key generation request."""
    username: str
    description: Optional[str] = None


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Get JWT access token",
    description="Authenticate with username/password to receive JWT token"
)
async def login(request: Request, login_request: LoginRequest):
    # Rate limit: 5 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=5)
    """
    Authenticate and get JWT access token.
    
    For demo purposes, accepts any username/password.
    In production, validate against database.
    
    Args:
        login_request: Username and password
        
    Returns:
        JWT access token
    """
    # TODO: Validate against database
    # For demo: accept username "demo" with password "demo123"
    if login_request.username == "demo" and login_request.password == "demo123":
        # Create token
        token_data = {
            "sub": login_request.username,
            "scopes": ["read", "write"]
        }
        access_token = create_access_token(
            data=token_data,
            expires_delta=timedelta(hours=1)
        )
        
        request_logger.log_security_event(
            event_type="login_success",
            user_id=login_request.username,
            ip_address=request.client.host if request.client else "unknown",
            severity="info"
        )
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=3600
        )
    
    # Invalid credentials
    request_logger.log_security_event(
        event_type="login_failed",
        user_id=login_request.username,
        ip_address=request.client.host if request.client else "unknown",
        details="Invalid credentials",
        severity="warning"
    )
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.get(
    "/me",
    summary="Get current user info",
    description="Get information about the authenticated user"
)
async def get_current_user_info(
    request: Request,
    user: AuthUser = Depends(get_current_user)
):
    # Rate limit: 30 requests per minute
    rate_limiter.check_rate_limit(request, max_requests=30)
    """
    Get current authenticated user information.
    
    Requires authentication via API key or JWT token.
    """
    return {
        "user_id": user.user_id,
        "scopes": user.scopes,
        "is_admin": user.is_admin,
        "authentication_method": "api_key" if user.api_key else "jwt"
    }
