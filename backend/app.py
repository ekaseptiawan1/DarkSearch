from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DARKSEARCH_DB", BASE_DIR / "darksearch.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="DarkSearch API",
    version="0.1.0",
    description="Independent search API over pages indexed by the DarkSearch crawler.",
)

# Same-origin deployment is recommended. Override this list only for a known frontend.
allowed_origins = [
    origin.strip()
    for origin in os.getenv("DARKSEARCH_CORS_ORIGINS", "").split(",")
    if origin.strip()
]
if allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
    )


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def initialize_db() -> None:
    with connect() as db:
        db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(
                url UNINDEXED,
                title,
                content,
                tokenize='unicode61 remove_diacritics 2'
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS page_metadata (
                url TEXT PRIMARY KEY,
                fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


@app.on_event("startup")
def startup() -> None:
    initialize_db()


def make_match_query(raw: str) -> str:
    # Treat user input as terms, not as raw FTS operators.
    terms = re.findall(r"[\w-]{2,}", raw, flags=re.UNICODE)[:12]
    return " AND ".join('"' + term.replace('"', '""') + '"' for term in terms)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "DarkSearch API"}


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(10, ge=1, le=30),
) -> dict[str, Any]:
    query = make_match_query(q)
    if not query:
        return {"query": q, "count": 0, "results": []}

    try:
        with connect() as db:
            rows = db.execute(
                """
                SELECT url, title, snippet(pages, 2, '', '', ' … ', 24) AS snippet
                FROM pages
                WHERE pages MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (query, limit),
            ).fetchall()
    except sqlite3.OperationalError:
        # An empty index simply has no results yet.
        rows = []

    return {
        "query": q,
        "count": len(rows),
        "results": [
            {
                "title": row["title"] or row["url"],
                "url": row["url"],
                "snippet": row["snippet"] or "",
            }
            for row in rows
        ],
    }
