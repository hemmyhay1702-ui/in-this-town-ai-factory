from __future__ import annotations

from typing import Any


DEFAULT_POSITIONS = [(-2.4, 0.0, 0.0), (0.0, 0.0, 0.0), (2.4, 0.0, 0.0)]
LOCATION_PRESETS = {
    "maple street": {"camera": (0.0, -12.0, 5.5), "target": (0.0, 0.0, 1.8), "lighting": "day"},
    "town school": {"camera": (1.5, -11.5, 5.2), "target": (0.0, 0.0, 1.8), "lighting": "day"},
    "community hall": {"camera": (-1.5, -11.0, 5.0), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "town square": {"camera": (0.0, -12.5, 6.0), "target": (0.0, 0.0, 1.8), "lighting": "day"},
    "school hallway": {"camera": (0.0, -10.0, 4.5), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "classroom": {"camera": (0.0, -10.0, 4.6), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "maya's home": {"camera": (0.0, -10.5, 4.8), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "home": {"camera": (0.0, -10.5, 4.8), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "living room": {"camera": (0.0, -10.5, 4.8), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "bedroom": {"camera": (0.0, -9.5, 4.3), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "community centre": {"camera": (-1.5, -11.0, 5.0), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "shop": {"camera": (0.0, -10.5, 4.8), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
}

ACTION_RULES = (
    ("walk", ("walk", "run", "rush", "leave", "arrive", "approach", "chase", "follow")),
    ("point", ("point", "show", "reveal", "present", "indicate")),
    ("talk", ("talk", "say", "explain", "argue", "whisper", "announce", "ask", "tell")),
    ("react", ("react", "gasp", "stare", "look", "notice", "discover", "realise", "realize")),
    ("celebrate", ("celebrate", "cheer", "clap", "dance", "smile", "laugh")),
    ("comfort", ("comfort", "hug", "reassure", "apologise", "apologize", "console")),
)


def _infer_action(scene: dict[str, Any]) -> str:
    explicit = str(scene.get("action_type", "")).strip().lower()
    allowed = {name for name, _ in ACTION_RULES} | {"idle"}
    if explicit in allowed:
        return explicit
    text = " ".join(str(scene.get(key, "")) for key in ("visual_action", "beat", "narration")).lower()
    for action, words in ACTION_RULES:
        if any(word in text for word in words):
            return action
    return "idle"


def _shot_type(index: int, count: int, cast_size: int, action: str, emotion: str) -> str:
    if index == 0:
        return "wide_intro"
    if action in {"walk", "celebrate"}:
        return "tracking_wide" if cast_size > 1 else "tracking_medium"
    if action == "point":
        return "over_shoulder" if cast_size > 1 else "medium_close_up"
    if action in {"react", "comfort"} or emotion in {"surprise", "worry", "relief", "curiosity"}:
        return "reaction_close_up"
    if cast_size > 1:
        return "medium_two_shot" if index % 2 else "over_shoulder"
    return "medium_close_up" if index % 2 else "reaction_close_up"


def build_scene_plan(script: dict[str, Any], *, test_mode: bool = False, fps: int = 24) -> dict[str, Any]:
    """Turn each story beat into a timed, varied and action-aware Blender shot plan."""
    characters = script.get("characters", [])
    scenes = script.get("scenes", [])
    if not characters or not scenes:
        raise ValueError("A story must contain characters and scenes")
    character_names = [item["name"] for item in characters]
    if len(set(character_names)) != len(character_names):
        raise ValueError("Character names must be unique")
    render_fps = min(fps, 2) if test_mode else fps
    plans = []
    cursor = 1
    previous_location = None
    for index, story_scene in enumerate(scenes):
        present = story_scene.get("characters_present", [])
        unknown = set(present) - set(character_names)
        if unknown:
            raise ValueError(f"Scene {index + 1} contains unknown characters: {sorted(unknown)}")
        if not present:
            raise ValueError(f"Scene {index + 1} must contain at least one character")
        seconds = max(3, int(story_scene.get("duration_seconds", 8)))
        end = cursor + seconds * render_fps - 1
        location = str(story_scene.get("location", "Maple Street")).strip()
        preset = LOCATION_PRESETS.get(location.lower(), LOCATION_PRESETS["maple street"])
        action = _infer_action(story_scene)
        emotion = str(story_scene.get("emotional_direction", "neutral")).lower()
        positions = []
        for character_index, name in enumerate(present):
            base = DEFAULT_POSITIONS[character_index % len(DEFAULT_POSITIONS)]
            # Offset larger casts into a shallow semicircle rather than stacking them.
            if len(present) > 3:
                base = ((character_index - (len(present) - 1) / 2) * 1.45, 0.0, 0.0)
            positions.append({"character": name, "position": [base[0], base[1], base[2]]})
        shot_type = _shot_type(index, len(scenes), len(present), action, emotion)
        camera_move = "push_in" if shot_type in {"reaction_close_up", "medium_close_up"} else (
            "tracking" if action in {"walk", "celebrate"} else "slow_pan"
        )
        plans.append({
            "scene_number": index + 1,
            "shot_type": shot_type,
            "camera_move": camera_move,
            "beat": story_scene.get("beat", "Story"),
            "location": location,
            "location_changed": location.lower() != str(previous_location or "").lower(),
            "start_frame": cursor,
            "end_frame": end,
            "duration_seconds": seconds,
            "characters": positions,
            "camera": preset["camera"],
            "camera_target": preset["target"],
            "lighting": preset["lighting"],
            "visual_action": story_scene.get("visual_action", ""),
            "action_type": action,
            "narration": story_scene.get("narration", ""),
            "dialogue": story_scene.get("dialogue", []),
            "caption_text": story_scene.get("caption_text", ""),
            "emotional_direction": emotion,
            "transition": "cut" if index == 0 else "motivated_cut",
        })
        previous_location = location
        cursor = end + 1
    resolution_x, resolution_y = (320, 568) if test_mode else (1080, 1920)
    return {
        "format_version": 3,
        "title": script.get("title", "In This Town Story"),
        "fps": render_fps,
        "characters": characters,
        "scenes": plans,
        "frame_start": 1,
        "frame_end": cursor - 1,
        "estimated_duration_seconds": sum(item["duration_seconds"] for item in plans),
        "render": {
            "engine": "BLENDER_EEVEE_NEXT",
            "resolution_x": resolution_x,
            "resolution_y": resolution_y,
            "resolution_percentage": 100,
            "quality_profile": "smoke_test" if test_mode else "production",
            "samples": 8 if test_mode else 64,
        },
    }
