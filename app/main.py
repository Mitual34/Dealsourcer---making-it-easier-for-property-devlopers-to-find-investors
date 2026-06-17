import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api.v1 import auth, deals, investors, scoring, risk, outreach, quarantine, dashboard, settings, audit
from app.core.logging import setup_logging
from app.db.session import init_db, close_db

setup_logging()

# Bundled single-page frontend (served from the same origin as the API)
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
INDEX_FILE = os.path.join(FRONTEND_DIR, "index.html")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="DealSourcer API",
    version="1.0.0",
    description="Semi-autonomous AI platform for property development deal sourcing",
    lifespan=lifespan
)

# CORS - allow all for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(deals.router, prefix="/api/v1/deals", tags=["Deals"])
app.include_router(investors.router, prefix="/api/v1/investors", tags=["Investors"])
app.include_router(scoring.router, prefix="/api/v1/scoring", tags=["Scoring"])
app.include_router(risk.router, prefix="/api/v1/risk", tags=["Risk Gates"])
app.include_router(outreach.router, prefix="/api/v1/outreach", tags=["Outreach"])
app.include_router(quarantine.router, prefix="/api/v1/quarantine", tags=["Quarantine"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["Dashboard"])
app.include_router(settings.router, prefix="/api/v1/settings", tags=["Settings"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["Audit"])


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api")
async def api_info():
    return {
        "name": "DealSourcer API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


# Serve the frontend last so it doesn't shadow the API routes above.
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the bundled single-page app; fall back to API info if it's absent."""
    if os.path.exists(INDEX_FILE):
        return FileResponse(INDEX_FILE, media_type="text/html")
    return {
        "name": "DealSourcer API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }