"""Main FastAPI application."""

from fastapi import FastAPI
from app.api.routes import router

# Import workflows to register their tools
from app.workflows import code_review

app = FastAPI(
    title="Workflow Engine API",
    description="A minimal workflow/graph engine for agent workflows",
    version="1.0.0"
)

app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Workflow Engine API",
        "version": "1.0.0",
        "endpoints": {
            "create_graph": "POST /api/v1/graph/create",
            "run_graph": "POST /api/v1/graph/run",
            "run_graph_async": "POST /api/v1/graph/run-async",
            "get_state": "GET /api/v1/graph/state/{run_id}",
            "stream_logs": "WS /api/v1/graph/stream/{run_id}"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}

