"""SQLite connection helper and schema initialization for LocalBiz Connect."""

from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DEFAULT_DB_PATH = BASE_DIR / "data" / "localbiz.db"

_DB_LOCK = threading.Lock()


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Return the resolved SQLite database file path."""
    if db_path is not None:
        return Path(db_path)
    env_path = os.getenv("LOCALBIZ_DB_PATH", "").strip()
    if env_path:
        candidate = Path(env_path)
        return candidate if candidate.is_absolute() else BASE_DIR / candidate
    return DEFAULT_DB_PATH


def create_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with row factory and foreign keys."""
    if str(db_path) == ":memory:":
        conn = sqlite3.connect(":memory:", check_same_thread=False)
    else:
        resolved = resolve_db_path(db_path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(resolved), check_same_thread=False, timeout=15.0)
        conn.execute("PRAGMA journal_mode = WAL;")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create database tables and indexes if they do not exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with _DB_LOCK:
        conn.executescript(schema_sql)
        conn.commit()


@st.cache_resource
def get_cached_connection(db_path_str: str) -> sqlite3.Connection:
    """Return a cached SQLite connection for Streamlit and initialize schema/seed."""
    from db.seed_data import seed_demo_data

    conn = create_connection(db_path_str)
    init_schema(conn)
    seed_demo_data(conn)
    return conn


def get_db() -> sqlite3.Connection:
    """Get the active application database connection."""
    resolved = str(resolve_db_path())
    return get_cached_connection(resolved)
