from __future__ import annotations

import re
from typing import Any


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def originality_score(title: str, summary: str, previous: list[dict[str, str]]) -> float:
    candidate = _tokens(title + " " + summary)
    if not candidate:
        return 0.0
    similarities = []
    for item in previous:
        other = _tokens(item.get("title", "") + " " + item.get("summary", ""))
        if other:
            similarities.append(len(candidate & other) / len(candidate | other))
    return round(1.0 - max(similarities, default=0.0), 3)


def check_continuity(script: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    characters = {c["name"] for c in script.get("characters", [])}
    if len(characters) != len(script.get("characters", [])):
        errors.append("Character names must be unique.")
    scenes = script.get("scenes", [])
    if not scenes:
        errors.append("At least one scene is required.")
    numbers = [scene.get("scene_number") for scene in scenes]
    if numbers != list(range(1, len(scenes) + 1)):
        errors.append("Scene numbers must be sequential starting at 1.")
    for scene in scenes:
        unknown = set(scene.get("characters_present", [])) - characters
        if unknown:
            errors.append(f"Scene {scene.get('scene_number')} uses unknown characters: {sorted(unknown)}")
        if not scene.get("dialogue"):
            errors.append(f"Scene {scene.get('scene_number')} has no dialogue.")
        if not scene.get("location"):
            errors.append(f"Scene {scene.get('scene_number')} has no location.")
    return errors
