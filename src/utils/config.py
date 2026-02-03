"""
Configuration management using Pydantic Settings.
Loads settings from environment variables and .env file.
"""

from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import Optional
import logging


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database Configuration
    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="legalrag", alias="POSTGRES_DB")
    postgres_user: str = Field(default="legalrag_user", alias="POSTGRES_USER")
    postgres_password: str = Field(default="legalrag_password", alias="POSTGRES_PASSWORD")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_reload: bool = Field(default=True, alias="API_RELOAD")
    
    # LLM Configuration (Optional)
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4-turbo-preview", alias="OPENAI_MODEL")
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    ollama_host: str = Field(default="http://localhost:11434", alias="OLLAMA_HOST")
    ollama_model: str = Field(default="llama3.2", alias="OLLAMA_MODEL")
    
    # Provider Selection and Fallback
    default_llm_provider: str = Field(default="ollama", alias="DEFAULT_LLM_PROVIDER")
    fallback_providers: list[str] = Field(default=["gemini", "openai"], alias="FALLBACK_PROVIDERS")
    enable_provider_fallback: bool = Field(default=True, alias="ENABLE_PROVIDER_FALLBACK")
    llm_timeout_seconds: int = Field(default=120, alias="LLM_TIMEOUT_SECONDS")  # Reduced from 300s
    enable_streaming: bool = Field(default=False, alias="ENABLE_STREAMING")
    
    # Embedding Configuration
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL"
    )
    embedding_device: str = Field(default="cpu", alias="EMBEDDING_DEVICE")
    embedding_dimension: int = Field(default=384, alias="EMBEDDING_DIMENSION")
    
    # Retrieval Configuration
    retrieval_top_k: int = Field(default=10, alias="RETRIEVAL_TOP_K")
    retrieval_confidence_threshold: float = Field(
        default=0.75,
        alias="RETRIEVAL_CONFIDENCE_THRESHOLD"
    )
    rerank_top_k: int = Field(default=5, alias="RERANK_TOP_K")
    
    # BM25 Configuration
    bm25_k1: float = Field(default=1.5, alias="BM25_K1")
    bm25_b: float = Field(default=0.75, alias="BM25_B")
    
    # Chunking Configuration
    chunk_min_tokens: int = Field(default=100, alias="CHUNK_MIN_TOKENS")
    chunk_max_tokens: int = Field(default=512, alias="CHUNK_MAX_TOKENS")
    
    # Application Settings
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    enable_audit_logging: bool = Field(default=True, alias="ENABLE_AUDIT_LOGGING")
    
    # Security
    cors_origins: list[str] = Field(default=["*"], alias="CORS_ORIGINS")
    rate_limit_per_minute: int = Field(default=10, alias="RATE_LIMIT_PER_MINUTE")
    
    # Rate Limiting Backend
    rate_limiter_backend: str = Field(default="memory", alias="RATE_LIMITER_BACKEND")  # "memory" or "redis"
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    
    # Authentication
    jwt_secret_key: str = Field(default="change-me-in-production-use-openssl-rand-hex-32", alias="JWT_SECRET_KEY")
    valid_api_keys: str = Field(default="", alias="VALID_API_KEYS")  # Comma-separated
    
    # Input Validation
    max_question_length: int = Field(default=1000, alias="MAX_QUESTION_LENGTH")
    max_filename_length: int = Field(default=255, alias="MAX_FILENAME_LENGTH")
    
    # Quotas
    max_requests_per_day: int = Field(default=1000, alias="MAX_REQUESTS_PER_DAY")
    max_cost_per_day_usd: float = Field(default=10.0, alias="MAX_COST_PER_DAY_USD")
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is a valid logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()
    
    @field_validator("retrieval_confidence_threshold")
    @classmethod
    def validate_confidence_threshold(cls, v: float) -> float:
        """Validate confidence threshold is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError("Confidence threshold must be between 0 and 1")
        return v
    
    @property
    def database_url(self) -> str:
        """Get async PostgreSQL connection URL."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    @property
    def database_url_sync(self) -> str:
        """Get sync PostgreSQL connection URL (for Alembic migrations)."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def setup_logging():
    """Configure application logging."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
