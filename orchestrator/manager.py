from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path
from typing import Any

import yaml

from database.database import initialize_database
from orchestrator.job_tracker import JobTracker


def load_config(config_path: str | Path) -> dict[str, Any]:
    path = Path(config_path).resolve()
    with path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream) or {}
    root = path.parent.parent
    db_path = os.getenv("ITT_DATABASE_PATH", config.get("database", {}).get("path", "data/in_this_town.sqlite3"))
    if db_path != ":memory:" and not Path(db_path).is_absolute():
        db_path = str(root / db_path)
    config.setdefault("database", {})["path"] = db_path
    config.setdefault("database", {}).setdefault("timeout_seconds", 30)
    config.setdefault("logging", {})["level"] = os.getenv(
        "ITT_LOG_LEVEL", config.get("logging", {}).get("level", "INFO")
    )
    config.setdefault("app", {})["environment"] = os.getenv(
        "ITT_ENV", config.get("app", {}).get("environment", "development")
    )
    return config


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def run_smoke_job(config: dict[str, Any]) -> dict[str, str]:
    database_path = config["database"]["path"]
    timeout = config["database"]["timeout_seconds"]
    initialize_database(database_path, timeout)
    tracker = JobTracker(database_path, timeout)
    job = tracker.create_job(config["orchestrator"].get("smoke_job_type", "foundation_smoke"))
    for state in (
        "RESEARCHED", "SCRIPTED", "DIRECTED", "SCENES_CREATED", "RENDERED",
        "AUDIO_COMPLETE", "EDITED", "QUALITY_CHECKED", "APPROVED",
    ):
        job = tracker.transition(job.id, state)
    logging.getLogger(__name__).info("Foundation smoke job %s reached %s", job.id, job.status)
    return {"job_id": job.id, "status": job.status, "database_path": database_path}


def main() -> None:
    parser = argparse.ArgumentParser(description="In This Town AI Factory orchestrator")
    parser.add_argument("--config", default="config/settings.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    configure_logging(config["logging"]["level"])
    result = run_smoke_job(config)
    print(f"Job {result['job_id']} status={result['status']} database={result['database_path']}")


if __name__ == "__main__":
    main()
