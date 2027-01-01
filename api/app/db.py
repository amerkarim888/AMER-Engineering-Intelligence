"""SQLite persistence layer.

One local database file holds projects, notes, uploaded documents, their
retrieval chunks, calculation history, users/API keys and an audit trail.
SQLite keeps the whole workspace reproducible on a laptop with no cloud
dependency; the schema maps directly onto PostgreSQL for a hosted deployment
(see docs/ARCHITECTURE.md).
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

DB_PATH = Path(os.environ.get("AMER_DB_PATH", Path(__file__).resolve().parent.parent / "data" / "amer.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    mime TEXT NOT NULL,
    byte_size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    pages INTEGER NOT NULL DEFAULT 0,
    text TEXT NOT NULL DEFAULT '',
    analysis TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    page INTEGER NOT NULL DEFAULT 1,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS calculations (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    formula_id TEXT NOT NULL,
    target TEXT NOT NULL,
    inputs TEXT NOT NULL,
    result REAL NOT NULL,
    unit TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS experiments (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    case_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_notes_project ON notes(project_id);
CREATE INDEX IF NOT EXISTS idx_calcs_project ON calculations(project_id);
"""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
    _seed()


def _seed() -> None:
    """Create a demo project and a demo admin key on first run only."""
    from .auth import hash_key

    with connect() as conn:
        if conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"] == 0:
            pid = new_id("prj")
            conn.execute(
                "INSERT INTO projects (id, name, description, created_at, updated_at) VALUES (?,?,?,?,?)",
                (pid, "Riverside Pump Station Upgrade",
                 "Reference workspace: hydraulic and structural checks for a municipal pump station retrofit.",
                 now(), now()),
            )
            conn.execute(
                "INSERT INTO notes (id, project_id, title, body, tags, created_at) VALUES (?,?,?,?,?,?)",
                (new_id("note"), pid, "Design basis",
                 "Design flow 180 L/s, total head 42 m, two duty pumps with one standby. "
                 "Suction line DN300, discharge DN250. Concrete plinth designed to ACI 318.",
                 "hydraulics,design-basis", now()),
            )
        if conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] == 0:
            demo_key = os.environ.get("AMER_DEMO_ADMIN_KEY", "amer-dev-admin-key")
            conn.execute(
                "INSERT INTO users (id, name, role, key_hash, created_at) VALUES (?,?,?,?,?)",
                (new_id("usr"), "Local admin", "admin", hash_key(demo_key), now()),
            )


def audit(actor: str, action: str, detail: str = "") -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO audit (id, ts, actor, action, detail) VALUES (?,?,?,?,?)",
            (new_id("aud"), now(), actor, action, detail[:500]),
        )


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {k: row[k] for k in row.keys()}


def project_summary(conn: sqlite3.Connection, project_id: str) -> Dict[str, Any]:
    docs = conn.execute("SELECT COUNT(*) c FROM documents WHERE project_id=?", (project_id,)).fetchone()["c"]
    notes = conn.execute("SELECT COUNT(*) c FROM notes WHERE project_id=?", (project_id,)).fetchone()["c"]
    calcs = conn.execute("SELECT COUNT(*) c FROM calculations WHERE project_id=?", (project_id,)).fetchone()["c"]
    return {"documents": docs, "notes": notes, "calculations": calcs}


def stats() -> Dict[str, Any]:
    with connect() as conn:
        g = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
        return {
            "projects": g("SELECT COUNT(*) FROM projects"),
            "documents": g("SELECT COUNT(*) FROM documents"),
            "chunks": g("SELECT COUNT(*) FROM chunks"),
            "calculations": g("SELECT COUNT(*) FROM calculations"),
            "notes": g("SELECT COUNT(*) FROM notes"),
            "words_indexed": g("SELECT COALESCE(SUM(LENGTH(text) - LENGTH(REPLACE(text, ' ', '')) + 1), 0) FROM chunks"),
        }
