from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DB_PATH = BASE_DIR / "dashboard.db"
SCHEMA_PATH = PROJECT_DIR / "DATABASE" / "schema.sql"
SEED_PATH = PROJECT_DIR / "DATABASE" / "seed.sql"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def initialize_database():
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Cannot find {SCHEMA_PATH}")
    with get_connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        if SEED_PATH.exists():
            conn.executescript(SEED_PATH.read_text(encoding="utf-8"))
    return str(DB_PATH)
