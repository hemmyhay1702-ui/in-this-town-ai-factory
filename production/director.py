from __future__ import annotations

from typing import Any


DEFAULT_POSITIONS = [(-2.2, 0.0, 0.0), (0.0, 0.0, 0.0), (2.2, 0.0, 0.0)]
LOCATION_PRESETS = {
    "maple street": {"camera": (0.0, -10.5, 5.2), "target": (0.0, 0.0, 1.8), "lighting": "day"},
    "town school": {"camera": (2.0, -10.0, 5.0), "target": (0.0, 0.0, 1.8), "lighting": "day"},
    "community hall": {"camera": (-2.2, -9.8, 4.8), "target": (0.0, 0.0, 1.8), "lighting": "warm"},
    "town square": {"camera": (0.0, -11.0, 5.4), "target": (0.0, 0.0, 1.8), "lighting": "day"},
}


def build_scene_plan(script: dict[str, Any], *, test_mode: bool = False, fps: int = 30) -> dict[str, Any]:
    """Translate a Phase 2 story into deterministic, Blender-ready scene instructions.

    Test mode lowers frame rate and resolution, but deliberately preserves each
    scene's duration so the smoke-render MP4 verifies the complete story timeline.
    """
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
    for index, scene in enumerate(scenes):
        present = scene.get("characters_present", [])
        unknown = set(present) - set(character_names)
        if unknown:
            raise ValueError(f"Scene {index + 1} contains unknown characters: {sorted(unknown)}")
        if not present:
            raise ValueError(f"Scene {index + 1} must contain at least one character")
        seconds = max(2, int(scene.get("duration_seconds", 8)))
        end = cursor + seconds * render_fps - 1
        location = str(scene.get("location", "Maple Street"))
        preset = LOCATION_PRESETS.get(location.lower(), LOCATION_PRESETS["maple street"])
        positions = []
        for character_index, name in enumerate(present):
            base = DEFAULT_POSITIONS[character_index % len(DEFAULT_POSITIONS)]
            positions.append({"character": name, "position": [base[0], base[1], base[2]]})
        if index == 0:
            shot_type = "wide_intro"
        elif index == 1:
            shot_type = "medium_two_shot" if len(present) > 1 else "medium_close_up"
        elif index == 2:
            shot_type = "over_shoulder" if len(present) > 1 else "reaction_close_up"
        elif index == 3:
            shot_type = "reaction_close_up"
        else:
            shot_type = "medium_two_shot" if len(present) > 1 else "medium_close_up"
        plans.append({
            "scene_number": index + 1,
            "shot_type": shot_type,
            "beat": scene.get("beat", "Story"),
            "location": location,
            "start_frame": cursor,
            "end_frame": end,
            "duration_seconds": seconds,
            "characters": positions,
            "camera": preset["camera"],
            "camera_target": preset["target"],
            "lighting": preset["lighting"],
            "visual_action": scene.get("visual_action", ""),
            "narration": scene.get("narration", ""),
            "dialogue": scene.get("dialogue", []),
            "caption_text": scene.get("caption_text", ""),
            "emotional_direction": scene.get("emotional_direction", "neutral"),
            "transition": "cut",
        })
        cursor = end + 1
    resolution_x = 320 if test_mode else 1080
    resolution_y = 568 if test_mode else 1920
    return {
        "format_version": 2,
        "title": script.get("title", "In This Town Story"),
        "fps": render_fps,
        "characters": characters,
        "scenes": plans,
        "frame_start": 1,
        "frame_end": cursor - 1,
        "estimated_duration_seconds": sum(item["duration_seconds"] for item in plans),
        "render": {"engine": "BLENDER_EEVEE_NEXT",
                   "resolution_x": resolution_x, "resolution_y": resolution_y,
                   "resolution_percentage": 100},
    }
