"""
Rate limiting with configurable backend: in-memory or Redis.
Production: Use Redis for multi-server deployments.
Development: Use in-memory for simplicity.
"""

import logging
import time
import os
from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime, timedelta
from fastapi import HTTPException, Request
from starlette.status import HTTP_429_TOO_MANY_REQUESTS

logger = logging.getLogger(__name__)

# Try to import Redis (optional dependency)
try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - using in-memory rate limiter")


class RedisRateLimiter:
    """
    Redis-backed rate limiter for production multi-server deployments.
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        """Initialize Redis connection."""
        if not REDIS_AVAILABLE:
            raise ImportError("redis package required for Redis rate limiter. Install: pip install redis")
        
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        self.window_seconds = 60  # 1 minute window
        logger.info(f"Redis rate limiter configured: {redis_url}")
    
    async def _get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self.redis_client is None:
            self.redis_client = await redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
        return self.redis_client
    
    def _get_user_key(self, request: Request) -> str:
        """Get unique identifier for rate limiting."""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"ratelimit:apikey:{api_key}"
        
        # Try JWT token
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            return f"ratelimit:token:{auth[7:20]}"
        
        # Fall back to IP
        return f"ratelimit:ip:{request.client.host if request.client else 'unknown'}"
    
    async def check_rate_limit(self, request: Request, max_requests: int = 100) -> bool:
        """
        Check if request is within rate limit using Redis.
        
        Args:
            request: FastAPI request
            max_requests: Maximum requests per minute
            
        Returns:
            True if allowed, raises HTTPException if rate limited
        """
        user_key = self._get_user_key(request)
        r = await self._get_redis()
        
        # Use Redis sorted set to track requests in time window
        current_time = time.time()
        window_start = current_time - self.window_seconds
        
        # Remove old entries
        await r.zremrangebyscore(user_key, 0, window_start)
        
        # Count requests in current window
        current_count = await r.zcard(user_key)
        
        if current_count >= max_requests:
            # Rate limited
            retry_after = self.window_seconds
            logger.warning(
                f"Rate limit exceeded for {user_key}: "
                f"{current_count}/{max_requests} requests in last {self.window_seconds}s"
            )
            raise HTTPException(
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)}
            )
        
        # Add current request
        await r.zadd(user_key, {str(current_time): current_time})
        
        # Set expiry on key (cleanup)
        await r.expire(user_key, self.window_seconds * 2)
        
        logger.debug(f"Rate limit OK for {user_key}: {current_count + 1}/{max_requests}")
        return True
    
    async def close(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()


class InMemoryRateLimiter:
    """
    Simple in-memory rate limiter for development.
    For production, use Redis-backed limiter.
    """
    
    def __init__(self):
        # {user_key: [(timestamp, count)]}
        self.requests: Dict[str, list] = defaultdict(list)
        self.window_seconds = 60  # 1 minute window
    
    def _get_user_key(self, request: Request) -> str:
        """Get unique identifier for rate limiting."""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"apikey:{api_key}"
        
        # Try JWT token
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            return f"token:{auth[7:20]}"
        
        # Fall back to IP
        return f"ip:{request.client.host if request.client else 'unknown'}"
    
    def _cleanup_old_requests(self, user_key: str):
        """Remove requests older than the window."""
        cutoff = time.time() - self.window_seconds
        self.requests[user_key] = [
            (ts, count) for ts, count in self.requests[user_key]
            if ts > cutoff
        ]
    
    def check_rate_limit(self, request: Request, max_requests: int = 100) -> bool:
        """
        Check if request is within rate limit.
        
        Args:
            request: FastAPI request
            max_requests: Maximum requests per minute
            
        Returns:
            True if allowed, raises HTTPException if rate limited
        """
        user_key = self._get_user_key(request)
        
        # Clean up old requests
        self._cleanup_old_requests(user_key)
        
        # Count recent requests
        current_count = sum(count for _, count in self.requests[user_key])
        
        if current_count >= max_requests:
            # Rate limited
            retry_after = self.window_seconds
            logger.warning(
                f"Rate limit exceeded for {user_key}: "
                f"{current_count}/{max_requests} requests in last {self.window_seconds}s"
            )
            raise HTTPException(
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)}
            )
        
        # Record this request
        self.requests[user_key].append((time.time(), 1))
        
        logger.debug(f"Rate limit OK for {user_key}: {current_count + 1}/{max_requests}")
        return True


# Initialize rate limiter based on configuration
def get_rate_limiter():
    """Get rate limiter based on environment configuration."""
    backend = os.getenv("RATE_LIMITER_BACKEND", "memory").lower()
    
    if backend == "redis":
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        if not REDIS_AVAILABLE:
            logger.error("Redis backend requested but redis package not installed. Falling back to in-memory.")
            return InMemoryRateLimiter()
        try:
            logger.info(f"Using Redis rate limiter: {redis_url}")
            return RedisRateLimiter(redis_url)
        except Exception as e:
            logger.error(f"Failed to initialize Redis rate limiter: {e}. Falling back to in-memory.")
            return InMemoryRateLimiter()
    else:
        logger.info("Using in-memory rate limiter (single-server mode)")
        return InMemoryRateLimiter()


# Global rate limiter instance
rate_limiter = get_rate_limiter()


def check_rate_limit(max_requests: int = 100):
    """
    Dependency for rate limiting endpoints.
    
    Usage:
        @app.get("/endpoint", dependencies=[Depends(check_rate_limit(10))])
        async def endpoint():
            return {"data": "value"}
    """
    async def rate_limit_dependency(request: Request):
        rate_limiter.check_rate_limit(request, max_requests)
    
    return rate_limit_dependency


# Convenience functions for different rate limit tiers
def rate_limit_strict():
    """5 requests per minute - for expensive operations."""
    return check_rate_limit(5)


def rate_limit_moderate():
    """10 requests per minute - for standard operations."""
    return check_rate_limit(10)


def rate_limit_relaxed():
    """100 requests per minute - for lightweight operations."""
    return check_rate_limit(100)
