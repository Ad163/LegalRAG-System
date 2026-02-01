# LegalRAG API Entry Point 
from fastapi import FastAPI 
from fastapi.middleware.cors import CORSMiddleware 
from contextlib import asynccontextmanager
from datetime import datetime
import logging

from src.utils.database import init_db, close_db
from src.utils.config import settings, setup_logging
from api.routes import documents, query, answer
from api.schemas.document_schemas import HealthCheckResponse

# Setup logging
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
    description="Production-Grade Legal RAG System",
    version="0.1.0",
    lifespan=lifespan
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
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(answer.router)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    return HealthCheckResponse(
        status="healthy",
        version="0.1.0",
        database="connected",
        timestamp=datetime.now()
    )
