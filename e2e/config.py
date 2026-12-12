"""Static test configuration: users, known seed data and paths."""

from dataclasses import dataclass
from pathlib import Path

E2E_DIR = Path(__file__).resolve().parent
REPO_ROOT = E2E_DIR.parent
REPORTS_DIR = E2E_DIR / "reports"
AUTH_DIR = E2E_DIR / ".auth"
DATA_DIR = E2E_DIR / "data"


@dataclass(frozen=True)
class User:
    username: str
    password: str
    full_name: str
    role: str


# Test users seeded by the app (backend/app/seed.py) — local test credentials only.
ADMIN = User("admin", "admin123", "Alex Admin", "admin")
VIEWER = User("viewer", "viewer123", "Vera Viewer", "viewer")


class Seed:
    """Facts about the sample data loaded by POST /api/test/seed."""

    CUSTOMER_COUNT = 12
    VEHICLE_COUNT = 6
    PAGE_SIZE = 10
    FIRST_CUSTOMER = "Acme Logistics"  # list is sorted by name
    GOLF = "Volkswagen Golf (2026)"
    GOLF_PRICE = "30000.00"
