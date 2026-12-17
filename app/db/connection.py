"""Dual-backend database connection layer (SQLite + PostgreSQL/Supabase) for LocalBiz Connect."""

from __future__ import annotations

import os
import re
import sqlite3
import ssl
import threading
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parents[2]
SQLITE_SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
PG_SCHEMA_PATH = Path(__file__).resolve().parent / "schema_pg.sql"
DEFAULT_DB_PATH = BASE_DIR / "data" / "localbiz.db"

_DB_LOCK = threading.Lock()

_INSERT_PK_MAP = {
    "users": "user_id",
    "businesses": "business_id",
    "products": "product_id",
    "offers": "offer_id",
    "enquiries": "enquiry_id",
    "analytics_events": "event_id",
}


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely read a configuration value from environment variables or st.secrets."""
    env_val = os.getenv(key)
    if env_val is not None and env_val.strip() != "":
        return env_val.strip()
    try:
        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            return val if val != "" else default
    except Exception:
        pass
    return default


def resolve_database_url(db_path: str | Path | None = None) -> str | None:
    """Return configured PostgreSQL DATABASE_URL unless an explicit SQLite path is given."""
    if db_path is not None:
        return None
    return get_secret("DATABASE_URL")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Return the resolved SQLite database file path."""
    if db_path is not None:
        return Path(db_path)
    env_path = get_secret("LOCALBIZ_DB_PATH")
    if env_path:
        candidate = Path(env_path)
        return candidate if candidate.is_absolute() else BASE_DIR / candidate
    return DEFAULT_DB_PATH


def _convert_qmarks_to_named(sql: str, params: tuple[Any, ...] | list[Any]) -> tuple[str, dict[str, Any]]:
    """Convert positional '?' SQL placeholders outside string literals to :p0, :p1, ..."""
    out: list[str] = []
    param_dict: dict[str, Any] = {}
    idx = 0
    in_single = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_single and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single = not in_single
        elif ch == "?" and not in_single:
            key = f"p{idx}"
            out.append(f":{key}")
            param_dict[key] = params[idx] if idx < len(params) else None
            idx += 1
        else:
            out.append(ch)
        i += 1
    return "".join(out), param_dict


def _normalize_pg_url(raw_url: str) -> tuple[str, dict[str, Any]]:
    """Normalize postgresql:// or postgres:// URL for SQLAlchemy + pg8000 with SSL support."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+pg8000://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+pg8000://" + url[len("postgresql://") :]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+pg8000://" + url[len("postgresql+psycopg2://") :]

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    sslmode = (qs.pop("sslmode", [""])[0] or "").lower()
    # Clean unsupported libpq-only query params for pg8000
    clean_query = urlencode({k: v[0] for k, v in qs.items()}, doseq=False)
    clean_url = urlunparse(parsed._replace(query=clean_query))

    connect_args: dict[str, Any] = {}
    host = (parsed.hostname or "").lower()
    if sslmode in ("require", "verify-ca", "verify-full") or "supabase" in host or "neon.tech" in host:
        ctx = ssl.create_default_context()
        if sslmode == "require" or "supabase" in host:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        connect_args["ssl_context"] = ctx
    return clean_url, connect_args


class _DictRow(dict):
    """Row supporting both dict['col'] and sqlite3.Row-style positional indexing row[0]."""

    def __getitem__(self, key: str | int) -> Any:
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class _UnifiedCursor:
    """Cursor wrapper providing fetchone/fetchall/lastrowid/rowcount across SQLite and PostgreSQL."""

    def __init__(
        self,
        rows: list[_DictRow] | None = None,
        lastrowid: int | None = None,
        rowcount: int = 0,
    ) -> None:
        self._rows = rows or []
        self._idx = 0
        self.lastrowid = lastrowid
        self.rowcount = rowcount

    def fetchone(self) -> _DictRow | None:
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchall(self) -> list[_DictRow]:
        rem = self._rows[self._idx :]
        self._idx = len(self._rows)
        return rem

    def __getitem__(self, item: int) -> Any:
        row = self.fetchone()
        if row is None:
            raise IndexError("No row returned")
        return list(row.values())[item]


class DBConnection:
    """Unified database connection wrapper supporting SQLite and PostgreSQL."""

    def __init__(
        self,
        backend: str,
        sqlite_conn: sqlite3.Connection | None = None,
        pg_engine: Engine | None = None,
    ) -> None:
        self.backend = backend
        self._sqlite = sqlite_conn
        self._pg_engine = pg_engine

    @property
    def is_persistent_cloud(self) -> bool:
        return self.backend == "postgres"

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
        if self.backend == "sqlite":
            assert self._sqlite is not None
            return self._sqlite.execute(sql, tuple(params))

        assert self._pg_engine is not None
        stripped = sql.strip().rstrip(";")
        upper = stripped.upper()
        returning_pk: str | None = None
        if upper.startswith("INSERT INTO ") and "RETURNING " not in upper:
            m = re.match(r"INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)", stripped, re.IGNORECASE)
            if m:
                tbl = m.group(1).lower()
                if tbl in _INSERT_PK_MAP:
                    returning_pk = _INSERT_PK_MAP[tbl]
                    stripped = f"{stripped} RETURNING {returning_pk}"

        named_sql, param_dict = _convert_qmarks_to_named(stripped, params)
        with self._pg_engine.begin() as conn:
            res = conn.execute(text(named_sql), param_dict)
            if res.returns_rows:
                keys = list(res.keys())
                rows = [_DictRow(zip(keys, r)) for r in res.fetchall()]
                last_id = int(rows[0][returning_pk]) if (returning_pk and rows) else None
                return _UnifiedCursor(rows=rows, lastrowid=last_id, rowcount=len(rows))
            return _UnifiedCursor(rows=[], lastrowid=None, rowcount=int(res.rowcount or 0))

    def executescript(self, script_sql: str) -> None:
        if self.backend == "sqlite":
            assert self._sqlite is not None
            self._sqlite.executescript(script_sql)
            return

        assert self._pg_engine is not None
        statements = [s.strip() for s in script_sql.split(";") if s.strip()]
        with self._pg_engine.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))

    def commit(self) -> None:
        if self.backend == "sqlite" and self._sqlite is not None:
            self._sqlite.commit()

    def close(self) -> None:
        if self.backend == "sqlite" and self._sqlite is not None:
            self._sqlite.close()
        elif self.backend == "postgres" and self._pg_engine is not None:
            self._pg_engine.dispose()


def create_connection(db_path: str | Path | None = None) -> DBConnection:
    """Open a database connection (PostgreSQL if DATABASE_URL is configured, else SQLite)."""
    pg_url = resolve_database_url(db_path)
    if pg_url:
        norm_url, connect_args = _normalize_pg_url(pg_url)
        engine = create_engine(
            norm_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            connect_args=connect_args,
        )
        return DBConnection(backend="postgres", pg_engine=engine)

    if str(db_path) == ":memory:":
        conn = sqlite3.connect(":memory:", check_same_thread=False)
    else:
        resolved = resolve_db_path(db_path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(resolved), check_same_thread=False, timeout=15.0)
        conn.execute("PRAGMA journal_mode = WAL;")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return DBConnection(backend="sqlite", sqlite_conn=conn)


def _migrate_sqlite_if_needed(conn: DBConnection) -> None:
    """Upgrade an existing v1 SQLite database in place while preserving existing records."""
    cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(businesses)").fetchall()
    }
    if not cols:
        return
    if "owner_id" not in cols:
        conn.execute("ALTER TABLE businesses ADD COLUMN owner_id INTEGER NULL")
    if "status" not in cols:
        conn.execute("ALTER TABLE businesses ADD COLUMN status TEXT NOT NULL DEFAULT 'approved'")
    if "rejection_reason" not in cols:
        conn.execute("ALTER TABLE businesses ADD COLUMN rejection_reason TEXT DEFAULT ''")
    if "updated_at" not in cols:
        conn.execute("ALTER TABLE businesses ADD COLUMN updated_at TIMESTAMP NULL")
    conn.commit()


def init_schema(conn: DBConnection) -> None:
    """Create tables/indexes and run safe backward-compatible migrations."""
    with _DB_LOCK:
        if conn.backend == "postgres":
            schema_sql = PG_SCHEMA_PATH.read_text(encoding="utf-8")
            conn.executescript(schema_sql)
        else:
            _migrate_sqlite_if_needed(conn)
            schema_sql = SQLITE_SCHEMA_PATH.read_text(encoding="utf-8")
            conn.executescript(schema_sql)
            conn.commit()


@st.cache_resource
def get_cached_connection(cache_key: str, db_path_override: str | None = None) -> DBConnection:
    """Return a cached DBConnection for Streamlit and initialize schema + sample seed data."""
    from db.seed_data import seed_demo_data

    conn = create_connection(db_path_override)
    init_schema(conn)
    seed_demo_data(conn)
    return conn


def get_db() -> DBConnection:
    """Get the active application database connection."""
    pg_url = resolve_database_url(None)
    if pg_url:
        return get_cached_connection(f"pg:{hash(pg_url)}", None)
    resolved = str(resolve_db_path())
    return get_cached_connection(f"sqlite:{resolved}", resolved)
