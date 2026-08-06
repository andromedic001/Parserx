from __future__ import annotations

import sys
from pathlib import Path


def resource_path(filename: str) -> Path:
    """Return a bundled resource path, compatible with PyInstaller."""
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return bundle_dir / filename


def application_directory() -> Path:
    """Return the folder containing the executable or source files."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = application_directory()
RESULTS_CSV_FILE = APP_DIR / "results.csv"
RESULTS_XLSX_FILE = APP_DIR / "results.xlsx"
SYNC_STATE_FILE = APP_DIR / "sync_state.json"
TOKEN_FILE = APP_DIR / "token.json"
CREDENTIALS_FILE = resource_path("credentials.json")
