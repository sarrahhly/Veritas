"""
veritas_api.main
================
Veritas FastAPI Application Entry Point.
"""

from __future__ import annotations

import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func

from .api import router
from .database import create_all_tables, SessionLocal
from .models import Company
from .seed import seed_database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("veritas_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager: ensure tables are created and seed data is populated."""
    if os.environ.get("VERITAS_TESTING") == "1":
        yield
        return

    logger.info("Initializing Veritas database...")
    create_all_tables()

    # Check if DB needs initial seeding
    with SessionLocal() as db:
        count = db.scalar(select(func.count(Company.id))) or 0
        if count == 0:
            logger.info("Empty database detected. Seeding canonical records...")
            seed_res = seed_database(db=db)
            logger.info(f"Seeding completed: {seed_res}")
        else:
            logger.info(f"Database already contains {count} companies. Skipping auto-seed.")

    yield
    logger.info("Shutting down Veritas API.")


app = FastAPI(
    title="Veritas Financial Screening API",
    description="Signals, never verdicts. Screens public financials of Indian listed companies using Altman Z-Score and Beneish M-Score.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS configuration for local React Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "project": "Veritas",
        "tagline": "Signals, never verdicts",
        "docs": "/docs",
        "health": "/api/health",
        "data_quality": "high_quality",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("veritas_api.main:app", host="0.0.0.0", port=8000, reload=True)
