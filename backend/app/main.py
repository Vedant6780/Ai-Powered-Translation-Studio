"""AI-Powered Translation Studio — FastAPI Application Entry Point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base

# Import all models so Base.metadata is populated
from app.models import user, project, segment, glossary, audit  # noqa: F401

# Import routers
from app.routers import (
    auth,
    projects,
    documents,
    translation,
    glossary as glossary_router,
    review,
    quality,
    training,
)

# Create tables (dev convenience — use Alembic in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Translation Studio API",
    description="AI-Powered Translation Studio with Translation Memory, RAG Pipeline, and Human-in-the-Loop Review",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers under /api/v1
API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(projects.router, prefix=API_PREFIX)
app.include_router(documents.router, prefix=API_PREFIX)
app.include_router(translation.router, prefix=API_PREFIX)
app.include_router(glossary_router.router, prefix=API_PREFIX)
app.include_router(review.router, prefix=API_PREFIX)
app.include_router(quality.router, prefix=API_PREFIX)
app.include_router(training.router, prefix=API_PREFIX)


@app.get("/")
def root():
    return {"message": "Translation Studio API", "version": "1.0.0", "docs": "/docs"}


@app.get(f"{API_PREFIX}/health")
def health_check():
    return {"status": "healthy", "service": "translation-studio"}
