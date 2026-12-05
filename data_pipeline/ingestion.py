"""Data ingestion utilities for SURYA INTELLIGENCE."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_RAW = PROJECT_ROOT.parent / "silent_fleet_data"
LOCAL_RAW = PROJECT_ROOT / "data" / "raw"


def resolve_raw_dir() -> Path:
    """Return raw dataset directory (local data/raw if telemetry exists, else ../silent_fleet_data)."""
    if (LOCAL_RAW / "telemetry").exists() and any((LOCAL_RAW / "telemetry").glob("*.csv")):
        return LOCAL_RAW
    if (WORKSPACE_RAW / "telemetry").exists():
        return WORKSPACE_RAW
    raise FileNotFoundError("Could not locate raw telemetry directory.")


def load_devices(raw_dir: Path | None = None) -> pd.DataFrame:
    r = raw_dir or resolve_raw_dir()
    return pd.read_csv(r / "devices.csv")


def load_catalogue(raw_dir: Path | None = None) -> pd.DataFrame:
    r = raw_dir or resolve_raw_dir()
    return pd.read_csv(r / "catalogue.csv")


def list_telemetry_csvs(raw_dir: Path | None = None) -> list[Path]:
    r = raw_dir or resolve_raw_dir()
    return sorted((r / "telemetry").glob("*.csv"))
