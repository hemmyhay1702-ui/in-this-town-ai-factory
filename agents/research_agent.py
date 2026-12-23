from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from database.database import connect


def initialize_research_storage(database_path: str) -> None:
    with connect(database_path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS research_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_name TEXT NOT NULL,
            source_url TEXT,
            title TEXT NOT NULL,
            published_at TEXT,
            duration_seconds INTEGER,
            views INTEGER,
            likes INTEGER,
            comments INTEGER,
            observed_at TEXT NOT NULL,
            themes_json TEXT NOT NULL DEFAULT '[]',
            hook_pattern TEXT,
            structure_notes TEXT,
            evidence_notes TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_research_observed ON research_records(observed_at);
        CREATE TABLE IF NOT EXISTS trend_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            report_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS stories (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            topic TEXT NOT NULL,
            summary TEXT NOT NULL,
            script_json TEXT NOT NULL,
            originality_score REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_stories_created ON stories(created_at);
        """)


def add_research_record(
    database_path: str, *, source_name: str, title: str,
    source_url: str | None = None, published_at: str | None = None,
    duration_seconds: int | None = None, views: int | None = None,
    likes: int | None = None, comments: int | None = None,
    themes: list[str] | None = None, hook_pattern: str | None = None,
    structure_notes: str | None = None, evidence_notes: str | None = None,
) -> int:
    if not source_name.strip() or not title.strip():
        raise ValueError("source_name and title are required")
    for label, value in (("duration_seconds", duration_seconds), ("views", views),
                         ("likes", likes), ("comments", comments)):
        if value is not None and value < 0:
            raise ValueError(f"{label} cannot be negative")
    initialize_research_storage(database_path)
    with connect(database_path) as db:
        cursor = db.execute(
            """INSERT INTO research_records
            (source_name, source_url, title, published_at, duration_seconds, views,
             likes, comments, observed_at, themes_json, hook_pattern,
             structure_notes, evidence_notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (source_name.strip(), source_url, title.strip(), published_at,
             duration_seconds, views, likes, comments,
             datetime.now(timezone.utc).isoformat(),
             json.dumps(sorted({t.strip().lower() for t in (themes or []) if t.strip()})),
             hook_pattern, structure_notes, evidence_notes),
        )
        return int(cursor.lastrowid)


def list_research_records(database_path: str, limit: int = 100) -> list[dict[str, Any]]:
    initialize_research_storage(database_path)
    with connect(database_path) as db:
        rows = db.execute(
            "SELECT * FROM research_records ORDER BY observed_at DESC LIMIT ?", (limit,)
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["themes"] = json.loads(item.pop("themes_json"))
        result.append(item)
    return result
