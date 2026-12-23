from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from production.director import build_scene_plan


def create_visual_plan(script: dict[str, Any], output_path: str | Path, *, test_mode: bool = False) -> dict[str, Any]:
    plan = build_scene_plan(script, test_mode=test_mode)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan
