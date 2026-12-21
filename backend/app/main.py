from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import get_settings
from app.database import SessionLocal, engine
from app.routers import (
    after_sales,
    analytics,
    auth,
    dashboard,
    documents,
    integrations,
    notifications,
    production,
    projects,
    quality,
    search,
    supply_chain,
    users,
)
from app.services.seed import seed_database, seed_extended_data

settings = get_settings()
logger = logging.getLogger("factoryiq")
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    if settings.APP_ENV.lower() == "production" and settings.SECRET_KEY == "change-this-secret-key-in-production":
        logger.warning("Default SECRET_KEY detected in production! Set a strong SECRET_KEY environment variable.")
    db = SessionLocal()
    try:
        seed_database(db)
        seed_extended_data(db)
        logger.info("Database seeding check completed successfully.")
    except Exception:
        db.rollback()
        logger.exception("Database seeding failed during application startup.")
        raise
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.2.0",
    description="Enterprise Manufacturing Management Portal API",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers under /api
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(production.router, prefix="/api")
app.include_router(quality.router, prefix="/api")
app.include_router(supply_chain.router, prefix="/api")
app.include_router(after_sales.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(integrations.router, prefix="/api")


@app.get("/", tags=["System"])
def root():
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "api_prefix": "/api",
    }


@app.get("/health", tags=["System"])
def health_check():
    """Verify API and SQLite database connectivity."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "database": "connected",
        "engine": "sqlite",
    }
