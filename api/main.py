# LegalRAG API Entry Point 
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware 
from fastapi.responses import JSONResponse
from starlette.responses import Response
from contextlib import asynccontextmanager
from datetime import datetime
import logging
import time

from src.utils.database import init_db, close_db
from src.utils.config import settings, setup_logging
from api.routes import documents, query, answer, auth
from api.routes import answer_secured
from api.schemas.document_schemas import HealthCheckResponse
from api.middleware.rate_limiter_v2 import rate_limiter, rate_limit_relaxed
from api.middleware.logging_config import setup_structured_logging, request_logger

# Setup structured logging
setup_structured_logging(log_level=settings.log_level, log_file="logs/api.log")
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events for application startup and shutdown."""
    # Startup
    logger.info("Starting LegalRAG API...")
    await init_db(settings.database_url, echo=False)
    logger.info("Database initialized")
    yield
    # Shutdown
    logger.info("Shutting down LegalRAG API...")
    await close_db()
    logger.info("Database connections closed")


app = FastAPI(
    title="LegalRAG API",
    description="Production-Grade Legal RAG System with Security & Monitoring",
    version="0.2.0",
    lifespan=lifespan
)

# Rate limiter configured in middleware

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests with timing and context."""
    start_time = time.time()
    
    # Process request
    try:
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000
        
        # Get user ID from headers (if authenticated)
        user_id = request.headers.get("X-API-Key", "anonymous")
        if user_id.startswith("legalrag_"):
            user_id = user_id.split("_")[1][:8]
        
        # Log request
        request_logger.log_request(
            endpoint=request.url.path,
            method=request.method,
            user_id=user_id,
            duration_ms=duration_ms,
            status_code=response.status_code,
            ip_address=request.client.host if request.client else "unknown"
        )
        
        return response
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(f"Request failed: {e}", exc_info=True)
        
        request_logger.log_error(
            error_type=type(e).__name__,
            error_message=str(e),
            endpoint=request.url.path,
            user_id=request.headers.get("X-API-Key", "anonymous")
        )
        
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)  # Authentication first
app.include_router(answer_secured.router)  # Secured answer endpoints
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(answer.router)  # Legacy unsecured endpoint (deprecated)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check(request: Request):
    """Health check endpoint."""
    # Check rate limit (100 requests/minute)
    rate_limiter.check_rate_limit(request, max_requests=100)
    
    return HealthCheckResponse(
        status="healthy",
        version="0.2.0",
        database="connected",
        timestamp=datetime.now()
    )
