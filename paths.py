"""Separate writable portable data from bundled, read-only program resources."""
from pathlib import Path
import sys

RESOURCE_DIR = Path(__file__).resolve().parent
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else RESOURCE_DIR
DATABASE_PATH = APP_DIR / 'vault.db'
