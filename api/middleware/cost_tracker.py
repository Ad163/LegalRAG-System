"""
Cost tracking and quota management.
Monitors LLM API usage and enforces budget limits.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict
from dataclasses import dataclass, field
from collections import defaultdict
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """Token usage tracking."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    
    def __add__(self, other: 'TokenUsage') -> 'TokenUsage':
        """Add two TokenUsage objects."""
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
            estimated_cost_usd=self.estimated_cost_usd + other.estimated_cost_usd
        )


@dataclass
class UserQuota:
    """Per-user quota configuration."""
    user_id: str
    max_requests_per_day: int = 1000
    max_cost_per_day_usd: float = 10.0
    requests_today: int = 0
    cost_today_usd: float = 0.0
    last_reset: datetime = field(default_factory=datetime.now)
    
    def reset_if_needed(self):
        """Reset daily counters if day has changed."""
        now = datetime.now()
        if (now - self.last_reset).days >= 1:
            self.requests_today = 0
            self.cost_today_usd = 0.0
            self.last_reset = now
            logger.info(f"Reset daily quota for user: {self.user_id}")
    
    def check_quota(self, estimated_cost: float = 0.0) -> bool:
        """
        Check if user is within quota.
        
        Args:
            estimated_cost: Estimated cost of next request
            
        Returns:
            True if within quota
        """
        self.reset_if_needed()
        
        if self.requests_today >= self.max_requests_per_day:
            return False
        
        if self.cost_today_usd + estimated_cost > self.max_cost_per_day_usd:
            return False
        
        return True
    
    def record_usage(self, cost: float):
        """Record usage against quota."""
        self.reset_if_needed()
        self.requests_today += 1
        self.cost_today_usd += cost
        logger.info(
            f"User {self.user_id}: {self.requests_today}/{self.max_requests_per_day} requests, "
            f"${self.cost_today_usd:.4f}/${self.max_cost_per_day_usd:.2f}"
        )


class CostTracker:
    """
    Tracks LLM API costs and enforces quotas.
    
    Pricing (approximate, as of 2026):
    - Gemini 2.5 Flash: $0.075/1M input tokens, $0.30/1M output tokens
    - GPT-4 Turbo: $10/1M input tokens, $30/1M output tokens
    - Ollama: Free (local)
    """
    
    # Pricing per million tokens (USD)
    PRICING = {
        "gemini-2.5-flash": {"input": 0.075, "output": 0.30},
        "gemini-2.5-pro": {"input": 1.25, "output": 5.00},
        "gpt-4-turbo-preview": {"input": 10.0, "output": 30.0},
        "gpt-4": {"input": 30.0, "output": 60.0},
        "ollama": {"input": 0.0, "output": 0.0},  # Free local
    }
    
    def __init__(self):
        self.user_quotas: Dict[str, UserQuota] = {}
        self.global_usage = TokenUsage()
    
    def get_user_quota(self, user_id: str) -> UserQuota:
        """Get or create user quota."""
        if user_id not in self.user_quotas:
            self.user_quotas[user_id] = UserQuota(user_id=user_id)
        return self.user_quotas[user_id]
    
    def calculate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> TokenUsage:
        """
        Calculate cost for token usage.
        
        Args:
            model: Model name
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens
            
        Returns:
            TokenUsage with cost calculation
        """
        # Normalize model name
        model_key = model.lower()
        for key in self.PRICING:
            if key in model_key:
                model_key = key
                break
        
        pricing = self.PRICING.get(model_key, self.PRICING["gemini-2.5-flash"])
        
        # Calculate cost in USD
        input_cost = (prompt_tokens / 1_000_000) * pricing["input"]
        output_cost = (completion_tokens / 1_000_000) * pricing["output"]
        total_cost = input_cost + output_cost
        
        return TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=total_cost
        )
    
    def check_quota(self, user_id: str, model: str, estimated_tokens: int = 1000) -> bool:
        """
        Check if user can make request within quota.
        
        Args:
            user_id: User identifier
            model: Model name
            estimated_tokens: Estimated tokens for request
            
        Returns:
            True if within quota
            
        Raises:
            HTTPException: If quota exceeded
        """
        quota = self.get_user_quota(user_id)
        
        # Estimate cost (conservative: assume all tokens are completion)
        estimated_usage = self.calculate_cost(model, 0, estimated_tokens)
        
        if not quota.check_quota(estimated_usage.estimated_cost_usd):
            if quota.requests_today >= quota.max_requests_per_day:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Daily request quota exceeded. Limit: {quota.max_requests_per_day}/day"
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Daily cost quota exceeded. Limit: ${quota.max_cost_per_day_usd:.2f}/day"
                )
        
        return True
    
    def record_usage(
        self,
        user_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ):
        """
        Record actual usage and cost.
        
        Args:
            user_id: User identifier
            model: Model name
            prompt_tokens: Actual prompt tokens used
            completion_tokens: Actual completion tokens used
        """
        usage = self.calculate_cost(model, prompt_tokens, completion_tokens)
        
        # Update user quota
        quota = self.get_user_quota(user_id)
        quota.record_usage(usage.estimated_cost_usd)
        
        # Update global usage
        self.global_usage = self.global_usage + usage
        
        logger.info(
            f"Usage recorded - Model: {model}, "
            f"Tokens: {usage.total_tokens}, "
            f"Cost: ${usage.estimated_cost_usd:.6f}"
        )
    
    def get_user_stats(self, user_id: str) -> dict:
        """Get usage statistics for user."""
        quota = self.get_user_quota(user_id)
        quota.reset_if_needed()
        
        return {
            "user_id": user_id,
            "requests_today": quota.requests_today,
            "max_requests_per_day": quota.max_requests_per_day,
            "cost_today_usd": round(quota.cost_today_usd, 4),
            "max_cost_per_day_usd": quota.max_cost_per_day_usd,
            "requests_remaining": quota.max_requests_per_day - quota.requests_today,
            "budget_remaining_usd": round(quota.max_cost_per_day_usd - quota.cost_today_usd, 4)
        }
    
    def get_global_stats(self) -> dict:
        """Get global usage statistics."""
        return {
            "total_tokens": self.global_usage.total_tokens,
            "total_cost_usd": round(self.global_usage.estimated_cost_usd, 4),
            "active_users": len(self.user_quotas)
        }


# Global cost tracker instance
cost_tracker = CostTracker()
