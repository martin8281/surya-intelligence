"""Backend application configuration."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DATA_PROCESSED_DIR = Path(os.getenv("SURYA_PROCESSED_DIR", PROJECT_ROOT / "data" / "processed"))
DATA_REPORTS_DIR = Path(os.getenv("SURYA_REPORTS_DIR", PROJECT_ROOT / "data" / "reports"))
DEFAULT_SQLITE_PATH = PROJECT_ROOT / "data" / "surya.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}")
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",")
    if o.strip()
]
