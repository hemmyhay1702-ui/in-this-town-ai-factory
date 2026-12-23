from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from database.database import connect
from database.models import Job

STATUSES = {
    "PENDING", "RESEARCHED", "SCRIPTED", "DIRECTED", "SCENES_CREATED",
    "RENDERED", "AUDIO_COMPLETE", "EDITED", "QUALITY_CHECKED",
    "APPROVED", "PUBLISHED", "FAILED", "RETRYING", "NEEDS_REVIEW", "CANCELLED",
}
TRANSITIONS = {
    "PENDING": {"RESEARCHED", "FAILED", "CANCELLED"},
    "RESEARCHED": {"SCRIPTED", "FAILED", "CANCELLED"},
    "SCRIPTED": {"DIRECTED", "FAILED", "CANCELLED"},
    "DIRECTED": {"SCENES_CREATED", "FAILED", "CANCELLED"},
    "SCENES_CREATED": {"RENDERED", "FAILED", "CANCELLED"},
    "RENDERED": {"AUDIO_COMPLETE", "FAILED", "CANCELLED"},
    "AUDIO_COMPLETE": {"EDITED", "FAILED", "CANCELLED"},
    "EDITED": {"QUALITY_CHECKED", "FAILED", "CANCELLED"},
    "QUALITY_CHECKED": {"APPROVED", "NEEDS_REVIEW", "FAILED", "CANCELLED"},
    "APPROVED": {"PUBLISHED", "CANCELLED"},
    "FAILED": {"RETRYING", "CANCELLED"},
    "RETRYING": {"PENDING", "FAILED", "CANCELLED"},
    "NEEDS_REVIEW": {"APPROVED", "CANCELLED"},
    "PUBLISHED": set(),
    "CANCELLED": set(),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_job(row: Any) -> Job:
    return Job(
        id=row["id"], job_type=row["job_type"], status=row["status"],
        payload=json.loads(row["payload_json"]),
        result=json.loads(row["result_json"]) if row["result_json"] else None,
        error_message=row["error_message"], attempts=row["attempts"],
        created_at=row["created_at"], updated_at=row["updated_at"],
        started_at=row["started_at"], completed_at=row["completed_at"],
    )


class JobTracker:
    def __init__(self, database_path: str, timeout_seconds: float = 30):
        self.database_path = database_path
        self.timeout_seconds = timeout_seconds

    def create_job(self, job_type: str, payload: dict[str, Any] | None = None) -> Job:
        now, job_id = _now(), str(uuid.uuid4())
        with connect(self.database_path, self.timeout_seconds) as db:
            db.execute(
                "INSERT INTO jobs (id, job_type, status, payload_json, created_at, updated_at) "
                "VALUES (?, ?, 'PENDING', ?, ?, ?)",
                (job_id, job_type, json.dumps(payload or {}, sort_keys=True), now, now),
            )
            row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _to_job(row)

    def get_job(self, job_id: str) -> Job | None:
        with connect(self.database_path, self.timeout_seconds) as db:
            row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _to_job(row) if row else None

    def list_jobs(self, status: str | None = None) -> list[Job]:
        with connect(self.database_path, self.timeout_seconds) as db:
            if status:
                rows = db.execute(
                    "SELECT * FROM jobs WHERE status = ? ORDER BY created_at", (status,)
                ).fetchall()
            else:
                rows = db.execute("SELECT * FROM jobs ORDER BY created_at").fetchall()
        return [_to_job(row) for row in rows]

    def transition(
        self, job_id: str, new_status: str, *,
        result: dict[str, Any] | None = None, error_message: str | None = None,
    ) -> Job:
        if new_status not in STATUSES:
            raise ValueError(f"Unknown job status: {new_status}")
        now = _now()
        with connect(self.database_path, self.timeout_seconds) as db:
            row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if row is None:
                raise KeyError(f"Job not found: {job_id}")
            current = row["status"]
            if new_status not in TRANSITIONS.get(current, set()):
                raise ValueError(f"Invalid job transition: {current} -> {new_status}")
            started_at = now if new_status == "RESEARCHED" and row["started_at"] is None else row["started_at"]
            completed_at = now if new_status in {"PUBLISHED", "FAILED", "CANCELLED"} else row["completed_at"]
            attempts = row["attempts"] + (1 if new_status == "RETRYING" else 0)
            db.execute(
                "UPDATE jobs SET status=?, result_json=COALESCE(?, result_json), "
                "error_message=?, attempts=?, updated_at=?, started_at=?, completed_at=? WHERE id=?",
                (new_status, json.dumps(result, sort_keys=True) if result is not None else None,
                 error_message, attempts, now, started_at, completed_at, job_id),
            )
            updated = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _to_job(updated)
