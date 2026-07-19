"""
BidOps AI — Application entrypoint.

M0 scope: FastAPI app instance + health check only.
Database, routers, and business logic are added in later milestones.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Enterprise Bid Decision Intelligence Platform",
    debug=settings.debug,
)

# Local-dev CORS: the frontend (Vite dev server) is served from a different
# origin/port than this API. Wide open ("*") is fine for a hackathon
# prototype talking to itself locally; tighten to specific origins before
# any real deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://bid-ops-open-ai-build-week.vercel.app"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["infrastructure"])
def health_check() -> dict:
    """Unversioned infrastructure health check — not part of the business API."""
    return {"status": "ok", "environment": settings.app_env}
