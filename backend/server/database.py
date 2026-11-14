from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent.parent

DB_PATH = BASE_DIR / "dashboard.db"
SCHEMA_PATH = PROJECT_DIR / "DATABASE" / "schema.sql"
SEED_PATH = PROJECT_DIR / "DATABASE" / "seed.sql"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate_database(conn):
    existing_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(users)").fetchall()
    }

    if "name" not in existing_columns:
        conn.execute(
            "ALTER TABLE users ADD COLUMN name TEXT NOT NULL DEFAULT ''"
        )

    if "title" not in existing_columns:
        conn.execute(
            "ALTER TABLE users ADD COLUMN title TEXT NOT NULL DEFAULT ''"
        )

    if "unit_id" not in existing_columns:
        conn.execute(
            "ALTER TABLE users ADD COLUMN unit_id INTEGER REFERENCES units(unit_id)"
        )


def initialize_database():
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Cannot find {SCHEMA_PATH}")

    with get_connection() as conn:
        conn.executescript(
            SCHEMA_PATH.read_text(encoding="utf-8")
        )

        if SEED_PATH.exists():
            conn.executescript(
                SEED_PATH.read_text(encoding="utf-8")
            )

        migrate_database(conn)

    return str(DB_PATH)
