from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import os

from agents.groq_client import chat_json
from production.director import build_scene_plan


ROOT = Path(__file__).resolve().parents[1]
ASSET_CATALOG_PATH = ROOT / "assets" / "asset_catalog.json"


def _ensure_character_actions(directive: dict[str, Any], planned: dict[str, Any]) -> dict[str, str]:
    """Fill missing per-character animation cues using the validated scene beat."""
    present_names = [item["character"] for item in planned.get("characters", [])]
    raw = directive.get("character_actions", {})
    if not isinstance(raw, dict):
        raw = {}
    actions = {
        str(name): str(description).strip()[:240]
        for name, description in raw.items()
        if name in present_names and isinstance(description, str) and description.strip()
    }
    allowed = {"idle", "walk", "point", "talk", "react", "celebrate", "comfort"}
    action_type = str(directive.get("action_type") or planned.get("action_type") or "react").lower()
    if action_type not in allowed:
        action_type = "react"
    visual = str(directive.get("visual_action") or planned.get("visual_action") or planned.get("narration") or "").strip()
    cues = {
        "idle": "reacts subtly, turning their head toward the main event",
        "walk": "walks purposefully toward the story's focus",
        "point": "points clearly toward the important object or reveal",
        "talk": "talks with an expressive hand gesture toward the other characters",
        "react": "reacts visibly, turning toward the event with an expressive gesture",
        "celebrate": "celebrates with an upbeat gesture and a happy expression",
        "comfort": "comforts another character with a gentle reassuring gesture",
    }
    for name in present_names:
        if name not in actions:
            actions[name] = f"{name} {cues[action_type]}. Beat: {visual[:90]}"[:240]
    return actions


def load_asset_catalog() -> dict[str, Any]:
    with ASSET_CATALOG_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def _normalise_ids(values: Any, catalogue: dict[str, Any], section: str, limit: int) -> list[str]:
    if not isinstance(values, list):
        return []
    allowed = catalogue.get(section, {})
    output: list[str] = []
    for value in values[:limit]:
        if not isinstance(value, str):
            continue
        candidate = value.strip().lower().replace("-", "_").replace(" ", "_")
        if candidate in allowed and candidate not in output:
            output.append(candidate)
    return output


def _apply_ai_scene_direction(script: dict[str, Any], plan: dict[str, Any]) -> None:
    """Ask Groq for production-ready visual direction and validate every asset reference."""
    catalogue = load_asset_catalog()
    prop_ids = list(catalogue.get("props", {}).keys())
    background_ids = list(catalogue.get("backgrounds", {}).keys())
    scene_briefs = [
        {
            "scene_number": scene.get("scene_number"),
            "beat": scene.get("beat"),
            "location": scene.get("location"),
            "characters_present": scene.get("characters_present", []),
            "narration": scene.get("narration", ""),
            "visual_action": scene.get("visual_action", ""),
            "emotional_direction": scene.get("emotional_direction", "neutral"),
        }
        for scene in script.get("scenes", [])
    ]
    system_prompt = (
        "You are the senior visual director for polished vertical Roblox-inspired 3D story videos. "
        "Turn each narrated story beat into a shootable animation sequence for Blender. Preserve "
        "the supplied plot, cast, locations and continuity. Never invent characters or events. "
        "Narration carries the story; character dialogue is selective. Every scene must show a clear "
        "physical action, readable emotion, purposeful composition and a visually specific setting. "
        "Return only one valid JSON object."
    )
    user_prompt = (
        "Create exactly one directive for every scene, in the same order. Avoid vague phrases such "
        "as 'they react': say who does what, where they look, and what changes on screen. Use "
        "character_actions keyed only by names present in that scene. Choose concrete props and "
        "background details ONLY by IDs from these catalogues; do not invent asset IDs. Use at most "
        "5 props and 5 background details per scene. "
        f"Valid prop IDs: {json.dumps(prop_ids)}. "
        f"Valid background IDs: {json.dumps(background_ids)}. "
        "Allowed action_type: idle, walk, point, talk, react, celebrate, comfort. "
        "Allowed camera_move: tracking, push_in, slow_pan. "
        "Allowed shot_type: wide_intro, tracking_wide, tracking_medium, over_shoulder, "
        "reaction_close_up, medium_close_up, medium_two_shot. "
        "Allowed lighting_mood: daylight, warm, cool, dramatic, evening. Include a short composition "
        "sentence describing foreground, character placement and background. director_notes should "
        "contain continuity constraints Blender should preserve. "
        "Return JSON with scene_directives, each containing scene_number, visual_action, action_type, "
        "camera_move, shot_type, props, background_details, character_actions, lighting_mood, "
        "composition and director_notes. "
        f"Scenes: {json.dumps(scene_briefs, ensure_ascii=False)}"
    )
    response = chat_json(system_prompt, user_prompt, max_tokens=6500)
    directives = response.get("scene_directives")
    if not isinstance(directives, list) or len(directives) != len(plan["scenes"]):
        raise ValueError("AI Scene Director returned the wrong number of scene directives.")
    allowed_actions = {"idle", "walk", "point", "talk", "react", "celebrate", "comfort"}
    allowed_moves = {"tracking", "push_in", "slow_pan"}
    allowed_shots = {
        "wide_intro", "tracking_wide", "tracking_medium", "over_shoulder",
        "reaction_close_up", "medium_close_up", "medium_two_shot",
    }
    allowed_lighting = {"daylight", "warm", "cool", "dramatic", "evening"}
    for planned, directive in zip(plan["scenes"], directives):
        if not isinstance(directive, dict):
            raise ValueError("AI Scene Director returned a malformed scene directive.")
        if directive.get("scene_number") != planned["scene_number"]:
            raise ValueError("AI Scene Director returned out-of-order scene directives.")
        if directive.get("action_type") in allowed_actions:
            planned["action_type"] = directive["action_type"]
        if directive.get("camera_move") in allowed_moves:
            planned["camera_move"] = directive["camera_move"]
        if directive.get("shot_type") in allowed_shots:
            planned["shot_type"] = directive["shot_type"]
        visual_action = directive.get("visual_action")
        if isinstance(visual_action, str) and visual_action.strip():
            planned["visual_action"] = visual_action.strip()[:700]
        character_actions = _ensure_character_actions(directive, planned)
        lighting = directive.get("lighting_mood", "daylight")
        planned["ai_director_details"] = {
            "props": _normalise_ids(directive.get("props"), catalogue, "props", 5),
            "background_details": _normalise_ids(directive.get("background_details"), catalogue, "backgrounds", 5),
            "character_actions": character_actions,
            "lighting_mood": lighting if lighting in allowed_lighting else "daylight",
            "composition": str(directive.get("composition", ""))[:300],
            "director_notes": str(directive.get("director_notes", ""))[:300],
            "applied_by_blender": False,
        }
    plan["scene_direction_method"] = "groq_llm"
    plan["visual_asset_catalog_version"] = catalogue.get("version", 1)


def create_visual_plan(script: dict[str, Any], output_path: str | Path, *, test_mode: bool = False) -> dict[str, Any]:
    plan = build_scene_plan(script, test_mode=test_mode)
    if os.getenv("GROQ_API", "").strip():
        _apply_ai_scene_direction(script, plan)
    else:
        plan["scene_direction_method"] = "offline_fallback"
        plan["visual_asset_catalog_version"] = load_asset_catalog().get("version", 1)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan
