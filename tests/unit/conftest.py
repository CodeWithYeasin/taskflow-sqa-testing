"""Unit-test setup: make the upstream backend importable and give it a valid config.

The backend is cloned to ./taskflow by scripts/setup.sh. Override the location with
TASKFLOW_BACKEND_DIR. No database or Redis is needed: repositories are mocked and the
refresh-token store gets an in-memory fake.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(os.getenv("TASKFLOW_BACKEND_DIR", ROOT / "taskflow" / "backend"))

if not BACKEND_DIR.exists():
    raise RuntimeError(f"Backend not found at {BACKEND_DIR}. Run scripts/setup.sh first.")

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "unit-test-secret-which-is-longer-than-32-chars")
