from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from database.database import connect
from agents.research_agent import initialize_research_storage


def analyse_trends(database_path: str) -> dict[str, Any]:
    initialize_research_storage(database_path)
    with connect(database_path) as db:
        rows = db.execute(
            "SELECT themes_json, views, likes, comments, hook_pattern FROM research_records"
        ).fetchall()
    counts: Counter[str] = Counter()
    evidence: dict[str, list[int]] = {}
    hooks: Counter[str] = Counter()
    for row in rows:
        for theme in json.loads(row["themes_json"]):
            counts[theme] += 1
            if row["views"] is not None:
                evidence.setdefault(theme, []).append(int(row["views"]))
        if row["hook_pattern"]:
            hooks[row["hook_pattern"]] += 1
    ranked = []
    for theme, count in counts.most_common():
        values = evidence.get(theme, [])
        ranked.append({
            "theme": theme,
            "record_count": count,
            "evidence_count": len(values),
            "average_views": round(sum(values) / len(values), 2) if values else None,
            "priority_score": round(count * (1 + min(len(values), 10) / 10), 2),
            "score_basis": "frequency plus availability of recorded view evidence; not a prediction of future views",
        })
    has_research = len(rows) > 0
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready" if has_research else "no_research_data",
        "research_record_count": len(rows),
        "themes": ranked,
        "hook_patterns": [{"pattern": p, "record_count": n} for p, n in hooks.most_common()],
        "recommendation": (
            "Trend rankings reflect only the manually entered records."
            if has_research else
            "Add verified research records before using trend rankings; no trends have been inferred or fabricated."
        ),
        "limitations": "Scores describe this stored sample only. Missing metrics are not estimated.",
    }
    with connect(database_path) as db:
        db.execute(
            "INSERT INTO trend_reports (created_at, report_json) VALUES (?, ?)",
            (report["created_at"], json.dumps(report, sort_keys=True)),
        )
    return report
