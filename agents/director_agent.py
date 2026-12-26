from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import os

from agents.groq_client import chat_json

from production.director import build_scene_plan


def _apply_ai_scene_direction(script: dict[str, Any], plan: dict[str, Any]) -> None:
    """Use the LLM as a scene director to refine concrete visual instructions."""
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
        "You are a visual director for polished vertical Roblox-style 3D story videos. "
        "Translate each story beat into specific, coherent animation direction. Preserve "
        "story facts and character identities. Never invent extra plot events or characters. "
        "Narration remains the main storytelling channel. Return only valid JSON."
    )
    user_prompt = (
        "For every supplied scene, return one directive in the same order. Make the action "
        "physically visible and specific; vary shots and camera movement to serve the beat; "
        "describe useful props and background details. Do not repeat generic idle poses. "
        "Use action_type only from idle, walk, point, talk, react, celebrate, comfort. "
        "Use camera_move only from tracking, push_in, slow_pan. Use shot_type only from "
        "wide_intro, tracking_wide, tracking_medium, over_shoulder, reaction_close_up, "
        "medium_close_up, medium_two_shot. Keep dialogue selective. Schema: "
        "{\"scene_directives\":[{\"scene_number\":1,\"visual_action\":\"specific staging\","
        "\"action_type\":\"walk\",\"camera_move\":\"tracking\","
        "\"shot_type\":\"tracking_wide\",\"props\":[\"prop\"],"
        "\"background_details\":[\"detail\"],\"character_actions\":"
        "{\"Character\":\"visible action\"},\"director_notes\":\"continuity note\"}]}. "
        f"Scenes: {json.dumps(scene_briefs, ensure_ascii=False)}"
    )
    response = chat_json(system_prompt, user_prompt, max_tokens=5000)
    directives = response.get("scene_directives")
    if not isinstance(directives, list) or len(directives) != len(plan["scenes"]):
        raise ValueError("AI Scene Director returned the wrong number of scene directives.")
    allowed_actions = {"idle", "walk", "point", "talk", "react", "celebrate", "comfort"}
    allowed_moves = {"tracking", "push_in", "slow_pan"}
    allowed_shots = {
        "wide_intro", "tracking_wide", "tracking_medium", "over_shoulder",
        "reaction_close_up", "medium_close_up", "medium_two_shot",
    }
    for planned, directive in zip(plan["scenes"], directives):
        if directive.get("scene_number") != planned["scene_number"]:
            raise ValueError("AI Scene Director returned out-of-order scene directives.")
        action = directive.get("action_type")
        move = directive.get("camera_move")
        shot = directive.get("shot_type")
        if action in allowed_actions:
            planned["action_type"] = action
        if move in allowed_moves:
            planned["camera_move"] = move
        if shot in allowed_shots:
            planned["shot_type"] = shot
        visual_action = directive.get("visual_action")
        if isinstance(visual_action, str) and visual_action.strip():
            planned["visual_action"] = visual_action.strip()
        planned["ai_director_details"] = {
            "props": directive.get("props", [])[:12],
            "background_details": directive.get("background_details", [])[:12],
            "character_actions": directive.get("character_actions", {}),
            "director_notes": directive.get("director_notes", ""),
        }
    plan["scene_direction_method"] = "groq_llm"


def create_visual_plan(script: dict[str, Any], output_path: str | Path, *, test_mode: bool = False) -> dict[str, Any]:
    plan = build_scene_plan(script, test_mode=test_mode)
    if os.getenv("GROQ_API", "").strip():
        _apply_ai_scene_direction(script, plan)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan
