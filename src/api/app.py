"""
FastAPI Application for Serendipity.

Main entry point for the API server.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import (
    briefs_router,
    events_router,
    exchange_router,
    feedback_router,
    users_router,
)

# Create FastAPI app
app = FastAPI(
    title="Serendipity API",
    description=(
        "API for Serendipity - AI agents that discover non-obvious "
        "connections between people at events."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "serendipity"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Serendipity API",
        "version": "0.1.0",
        "description": (
            "AI agents that discover non-obvious connections between people"
        ),
        "docs": "/docs",
        "endpoints": {
            "users": "/users",
            "events": "/events",
            "briefs": "/briefs",
            "exchange": "/exchange",
            "feedback": "/feedback",
        },
    }


# Include routers
app.include_router(users_router)
app.include_router(events_router)
app.include_router(briefs_router)
app.include_router(exchange_router)
app.include_router(feedback_router)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    print("Serendipity API starting up...")
    # In production, initialize database connections, etc.


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    print("Serendipity API shutting down...")
    # In production, close database connections, etc.


def create_app() -> FastAPI:
    """Factory function to create the app."""
    return app
