from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, deals, investors, scoring, risk, outreach, quarantine, dashboard, settings, audit
from app.core.logging import setup_logging
from app.db.session import init_db, close_db

setup_logging()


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


@app.get("/")
async def root():
    return {
        "name": "DealSourcer API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }