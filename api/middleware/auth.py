"""
Authentication middleware and utilities.
Supports API keys and JWT tokens for production security.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Security, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from jose import JWTError, jwt
from passlib.context import CryptContext

from src.utils.config import settings

logger = logging.getLogger(__name__)

# Security schemes
security = HTTPBearer()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT configuration
SECRET_KEY = settings.jwt_secret_key if hasattr(settings, 'jwt_secret_key') else "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


class AuthUser:
    """Authenticated user information."""
    def __init__(self, user_id: str, api_key: Optional[str] = None, scopes: list[str] = None):
        self.user_id = user_id
        self.api_key = api_key
        self.scopes = scopes or []
        self.is_admin = "admin" in self.scopes


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token.
    
    Args:
        data: Token payload data
        expires_delta: Token expiration time
        
    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password."""
    return pwd_context.hash(password)


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"Invalid token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[AuthUser]:
    """
    Verify API key from header.
    
    API keys should be stored in environment/database.
    Format: X-API-Key: legalrag_xxxxxxxxxxxx
    
    Args:
        api_key: API key from request header
        
    Returns:
        AuthUser if valid, None otherwise
    """
    if not api_key:
        return None
    
    # Load valid API keys from settings/database
    # For demo, using environment variable
    valid_keys = [k.strip() for k in settings.valid_api_keys.split(',') if k.strip()]
    
    if api_key in valid_keys:
        # Extract user ID from key or lookup in database
        user_id = api_key.split('_')[1] if '_' in api_key else "api_user"
        logger.info(f"API key authentication successful: {user_id}")
        return AuthUser(user_id=user_id, api_key=api_key, scopes=["read", "write"])
    
    logger.warning(f"Invalid API key attempted: {api_key[:10]}...")
    return None


async def verify_jwt_token(authorization: Optional[str] = None) -> Optional[AuthUser]:
    """
    Verify JWT token from Authorization header.
    
    Args:
        authorization: Authorization header value (optional)
        
    Returns:
        AuthUser with decoded token data, or None if no token provided
        
    Raises:
        HTTPException: If token is provided but invalid
    """
    if not authorization or not authorization.startswith("Bearer "):
        return None
        
    token = authorization[7:]  # Remove "Bearer " prefix
    payload = decode_token(token)
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    scopes = payload.get("scopes", [])
    logger.info(f"JWT authentication successful: {user_id}")
    return AuthUser(user_id=user_id, scopes=scopes)


async def get_current_user(request: Request) -> AuthUser:
    """
    Get current authenticated user from either API key or JWT.
    Tries API key first, then JWT.
    
    Args:
        request: FastAPI request object
    
    Returns:
        Authenticated user
        
    Raises:
        HTTPException: If no valid authentication provided
    """
    # Try API key first
    api_key = request.headers.get("X-API-Key")
    if api_key:
        user = await verify_api_key(api_key)
        if user:
            return user
    
    # Then try JWT
    authorization = request.headers.get("Authorization")
    if authorization:
        user = await verify_jwt_token(authorization)
        if user:
            return user
    
    # No valid authentication
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Provide either X-API-Key header or Bearer token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_optional_user(
    api_key_user: Optional[AuthUser] = Depends(verify_api_key),
) -> Optional[AuthUser]:
    """
    Get current user if authenticated, None otherwise.
    Use this for optional authentication endpoints.
    """
    return api_key_user


def require_admin(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """
    Require admin privileges.
    
    Args:
        user: Current authenticated user
        
    Returns:
        User if admin
        
    Raises:
        HTTPException: If user is not admin
    """
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return user
