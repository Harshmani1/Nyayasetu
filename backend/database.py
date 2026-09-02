"""SQLite-backed persistence for the document store and query history."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config import SEED_JSON_PATH

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "lexrag.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            source TEXT NOT NULL,
            text TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS query_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            engine TEXT NOT NULL,
            query TEXT NOT NULL,
            answer TEXT NOT NULL
        )
        """
    )
    conn.commit()


def init_db():
    with _connect() as conn:
        _ensure_tables(conn)
        if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
            _seed_from_json(conn)


def _seed_from_json(conn: sqlite3.Connection):
    if not SEED_JSON_PATH.exists():
        return
    payload = json.loads(SEED_JSON_PATH.read_text(encoding="utf-8"))
    docs = payload.get("documents", [])
    if not docs:
        return
    conn.executemany(
        "INSERT INTO documents (title, category, source, text) VALUES (?, ?, ?, ?)",
        [
            (doc["title"], doc.get("category", "General"), doc.get("source", "Local source"), doc["text"])
            for doc in docs
        ],
    )
    conn.commit()


def list_documents():
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, title, category, source, text FROM documents ORDER BY id"
        ).fetchall()
    return [{"id": str(row["id"]), "title": row["title"], "category": row["category"], "source": row["source"], "text": row["text"]} for row in rows]


def add_document(title: str, category: str, source: str, text: str) -> str:
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO documents (title, category, source, text) VALUES (?, ?, ?, ?)",
            (title, category, source, text),
        )
        conn.commit()
        return str(cursor.lastrowid)


def log_query(engine: str, query: str, answer: str) -> str:
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO query_log (timestamp, engine, query, answer) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), engine, query, answer),
        )
        conn.commit()
        return str(cursor.lastrowid)


def get_history(limit: int = 20):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, timestamp, engine, query, answer FROM query_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {
            "id": str(row["id"]),
            "timestamp": row["timestamp"],
            "engine": row["engine"],
            "query": row["query"],
            "answer": row["answer"],
        }
        for row in rows
    ]
