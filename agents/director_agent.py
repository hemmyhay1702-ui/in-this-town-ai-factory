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
    """Return one concrete, character-specific acting instruction for every visible cast member."""
    present_names = [item["character"] for item in planned.get("characters", [])]
    raw = directive.get("character_actions", {})
    if not isinstance(raw, dict):
        raw = {}
    actions = {
        str(name): str(description).strip()[:360]
        for name, description in raw.items()
        if name in present_names and isinstance(description, str) and description.strip()
    }
    visual = str(directive.get("visual_action") or planned.get("visual_action") or planned.get("narration") or "").strip()
    action_type = str(planned.get("action_type", "react")).lower()
    visual_lower = visual.lower()
    if action_type == "walk":
        fallback_action = "walks purposefully in the same screen direction, matching the scene's movement"
    elif action_type == "point":
        fallback_action = "points clearly toward the focal object so the audience notices it"
    elif action_type == "celebrate":
        fallback_action = "celebrates with an expressive, readable gesture"
    elif action_type == "comfort":
        fallback_action = "offers a supportive, reassuring gesture toward the other character"
    elif action_type == "talk":
        fallback_action = "speaks briefly with a visible hand gesture, without taking over the narration"
    elif action_type == "idle":
        fallback_action = "holds a natural idle pose and follows the focal action with their gaze"
    else:
        fallback_action = "reacts visibly to the event with a clear facial and body-language response"
    # Keep the fallback tied to the beat when the beat itself gives a more
    # specific movement cue, while always retaining the validated action.
    if action_type == "walk" and any(word in visual_lower for word in ("run", "rush", "hurry", "sprint")):
        fallback_action = "walks briskly or runs in the same screen direction, matching the scene's movement"
    for name in present_names:
        if name not in actions:
            actions[name] = f"{name} {fallback_action}. Beat: {visual[:110]}"[:360]
    return actions


def _normalise_asset_requirements(values: Any, catalogue: dict[str, Any], limit: int = 12) -> list[dict[str, Any]]:
    """Keep useful semantic asset requests while validating optional catalogue references."""
    if not isinstance(values, list):
        return []
    valid_ids = set(catalogue.get("props", {})) | set(catalogue.get("backgrounds", {}))
    output: list[dict[str, Any]] = []
    for item in values[:limit]:
        if not isinstance(item, dict):
            continue
        description = str(item.get("description", "")).strip()[:180]
        category = str(item.get("category", "")).strip().lower()
        purpose = str(item.get("purpose", "")).strip()[:160]
        if not description or category not in {"character", "environment", "prop", "animation", "material"}:
            continue
        preferred = str(item.get("preferred_catalogue_id", "")).strip().lower().replace("-", "_").replace(" ", "_")
        output.append({
            "category": category,
            "description": description,
            "purpose": purpose,
            "preferred_catalogue_id": preferred if preferred in valid_ids else None,
            "required": bool(item.get("required", False)),
        })
    return output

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
            "dialogue": scene.get("dialogue", []),
            "duration_seconds": scene.get("duration_seconds", 8),
        }
        for scene in script.get("scenes", [])
    ]
    system_prompt = (
        "You are the lead shot designer and animation director for polished vertical Roblox-inspired "
        "3D story videos. Convert each supplied story beat into a clear, physically producible shot "
        "plan. Preserve story facts, cast identity, location continuity and cause-and-effect. Never "
        "invent plot events or characters. Narration carries the plot; dialogue is selective. "
        "Think like a film director: every shot needs a subject, an action, a readable reaction, "
        "a motivated camera choice and a clear visual purpose. Return valid JSON only."
    )
    user_prompt = (
        "Create exactly one directive per supplied scene, in order. The instructions will be consumed "
        "by a production planner and Blender, so be concrete and internally consistent.\n"
        "VISUAL STORY RULES: show the event described by the narration rather than illustrating "
        "random decorative activity. Give the scene a beginning pose, a main visible action and a "
        "settled ending pose. State who performs each action, what they interact with, where they "
        "look, and how other present characters respond. Give every named character a distinct "
        "action; never assign the same generic reaction to the entire cast. Keep hands, faces and "
        "important story props visible. Do not add dialogue unless supplied.\n"
        "STAGING RULES: describe foreground, midground and background; assign each character a "
        "clear screen role and relative position (screen_left, screen_center, screen_right, "
        "foreground, background). Identify the focal_subject and the most important prop. Do not "
        "crowd the frame. Keep a consistent screen direction when a character continues moving "
        "between adjacent scenes.\n"
        "CAMERA RULES: choose a shot_type and camera_move that serve the beat; specify camera "
        "framing, approximate lens_mm (24-85), camera_height (low, eye_level, high), and focus "
        "subject. Use close-ups for emotional reveals, wide shots to establish locations, and "
        "over-shoulder shots only when the foreground character does not hide the subject.\n"
        "ASSET RULES: request only objects that are visibly useful to the action or setting. Use "
        "catalogue IDs only for props/background_details. Also provide semantic asset_requirements "
        "so a future asset manager can match real downloaded models and animations. Never pretend "
        "an unavailable model already exists. Include category, description, purpose, required, "
        "and preferred_catalogue_id (null when no catalogue match exists).\n"
        "Use at most 5 prop IDs and 5 background IDs. Valid prop IDs: "
        f"{json.dumps(prop_ids)}. Valid background IDs: {json.dumps(background_ids)}. "
        "Allowed action_type: idle, walk, point, talk, react, celebrate, comfort. "
        "Allowed camera_move: tracking, push_in, slow_pan. "
        "Allowed shot_type: wide_intro, tracking_wide, tracking_medium, over_shoulder, "
        "reaction_close_up, medium_close_up, medium_two_shot. "
        "Allowed lighting_mood: daylight, warm, cool, dramatic, evening. "
        "Return JSON {scene_directives:[{scene_number,visual_action,action_type,camera_move,"
        "shot_type,props,background_details,character_actions,asset_requirements,lighting_mood,"
        "composition,focal_subject,staging,camera_framing,lens_mm,camera_height,continuity_notes,"
        "director_notes}]}. staging must be an object with character_positions (mapping each "
        "present character to a short screen-position string), foreground, midground, background. "
        "composition should explain the visual hierarchy in one or two sentences. "
        "OUTPUT BUDGET: Keep every field concise. Use short phrases, not paragraphs; " +
        "character_actions must be one short action per present character; asset_requirements " +
        "should contain only essential visible assets. Return compact JSON for every scene.\\n" +
        f"Scenes: {json.dumps(scene_briefs, ensure_ascii=False)}"
    )
    response = chat_json(system_prompt, user_prompt, max_tokens=900)
    directives = response.get("scene_directives")
    if not isinstance(directives, list):
        raise ValueError("AI Scene Director response is missing the scene_directives list.")

    # A compact response can occasionally omit a late scene when the model
    # reaches its output budget. Keep the production pipeline moving: align
    # valid directives by scene_number and use safe, story-derived defaults
    # for any missing scene rather than shifting later directions onto the
    # wrong beats or aborting before Blender can render.
    directives_by_number: dict[int, dict[str, Any]] = {}
    for item in directives:
        if not isinstance(item, dict):
            continue
        try:
            number = int(item.get("scene_number"))
        except (TypeError, ValueError):
            continue
        if number not in directives_by_number:
            directives_by_number[number] = item
    expected_numbers = [int(scene["scene_number"]) for scene in plan["scenes"]]
    missing_numbers = [number for number in expected_numbers if number not in directives_by_number]
    if missing_numbers:
        print(
            "AI Scene Director omitted scene directives "
            f"{missing_numbers}; applying safe per-scene fallback directions."
        )
    directives = [directives_by_number.get(number, {}) for number in expected_numbers]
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
        if directive.get("scene_number") not in (None, planned["scene_number"], str(planned["scene_number"])):
            raise ValueError("AI Scene Director returned a mismatched scene number.")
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
        staging = directive.get("staging") if isinstance(directive.get("staging"), dict) else {}
        character_positions = staging.get("character_positions", {})
        if not isinstance(character_positions, dict):
            character_positions = {}
        present_names = {item["character"] for item in planned.get("characters", [])}
        character_positions = {
            str(name): str(position).strip()[:80]
            for name, position in character_positions.items()
            if name in present_names and isinstance(position, str) and position.strip()
        }
        asset_requirements = _normalise_asset_requirements(directive.get("asset_requirements"), catalogue)
        lens = directive.get("lens_mm", 50)
        try:
            lens = max(24, min(85, int(lens)))
        except (TypeError, ValueError):
            lens = 50
        camera_height = str(directive.get("camera_height", "eye_level")).lower()
        if camera_height not in {"low", "eye_level", "high"}:
            camera_height = "eye_level"
        planned["ai_director_details"] = {
            "props": _normalise_ids(directive.get("props"), catalogue, "props", 5),
            "background_details": _normalise_ids(directive.get("background_details"), catalogue, "backgrounds", 5),
            "character_actions": character_actions,
            "asset_requirements": asset_requirements,
            "lighting_mood": lighting if lighting in allowed_lighting else "daylight",
            "composition": str(directive.get("composition", ""))[:500],
            "focal_subject": str(directive.get("focal_subject", ""))[:160],
            "staging": {
                "character_positions": character_positions,
                "foreground": str(staging.get("foreground", ""))[:180],
                "midground": str(staging.get("midground", ""))[:180],
                "background": str(staging.get("background", ""))[:180],
            },
            "camera_framing": str(directive.get("camera_framing", ""))[:180],
            "lens_mm": lens,
            "camera_height": camera_height,
            "continuity_notes": str(directive.get("continuity_notes", ""))[:300],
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
