"""Test-support API — only mounted when LF_ENABLE_TEST_API=true. Never enable outside local dev.

POST /api/test/reset  -> empty database with only the two test users
POST /api/test/seed   -> reset + fixed sample customers and vehicles
"""

from typing import Any

from fastapi import APIRouter, Request

from app import services
from app.seed import reset_database

router = APIRouter(prefix="/api/test", tags=["test-support"])


@router.post("/reset")
def reset(request: Request) -> dict[str, Any]:
    db = request.app.state.db
    reset_database(db, with_sample_data=False)
    with db.session_factory() as session:
        return {"detail": "Database reset", "counts": services.dashboard_counts(session)}


@router.post("/seed")
def seed(request: Request) -> dict[str, Any]:
    db = request.app.state.db
    reset_database(db, with_sample_data=True)
    with db.session_factory() as session:
        return {
            "detail": "Database reset with sample data",
            "counts": services.dashboard_counts(session),
        }
