from agents.director_agent import _apply_ai_scene_direction
from production.director import build_scene_plan


def _story():
    return {
        "characters": [{"name": "Maya"}, {"name": "Leo"}],
        "scenes": [{
            "characters_present": ["Maya", "Leo"], "duration_seconds": 5,
            "location": "Classroom", "visual_action": "Maya finds a note beside Leo's bag",
            "narration": "Maya noticed a note on the desk.", "emotional_direction": "curiosity",
        }]
    }


def test_ai_director_details_are_validated_and_attached(monkeypatch):
    response = {"scene_directives": [{
        "scene_number": 1, "visual_action": "Maya leans toward the desk and points at the note.",
        "action_type": "point", "camera_move": "push_in", "shot_type": "medium_close_up",
        "props": ["envelope", "school_bag", "made_up_asset"],
        "background_details": ["wall_poster", "window"],
        "character_actions": {"Maya": "points at the note", "Leo": "looks down at the desk",
                              "Unknown": "walks into the room"},
        "lighting_mood": "warm", "composition": "Desk foreground; characters in a medium two-shot.",
        "director_notes": "Keep the note visible."
    }]}
    monkeypatch.setattr("agents.director_agent.chat_json", lambda *args, **kwargs: response)
    plan = build_scene_plan(_story())
    _apply_ai_scene_direction(_story(), plan)
    scene = plan["scenes"][0]
    assert scene["action_type"] == "point"
    assert scene["camera_move"] == "push_in"
    assert scene["shot_type"] == "medium_close_up"
    assert scene["ai_director_details"]["props"] == ["envelope", "school_bag"]
    assert scene["ai_director_details"]["background_details"] == ["wall_poster", "window"]
    assert set(scene["ai_director_details"]["character_actions"]) == {"Maya", "Leo"}
    assert scene["ai_director_details"]["lighting_mood"] == "warm"


def test_ai_director_fills_missing_scene_directive_with_safe_fallback(monkeypatch, capsys):
    monkeypatch.setattr("agents.director_agent.chat_json", lambda *args, **kwargs: {"scene_directives": []})
    plan = build_scene_plan(_story())
    _apply_ai_scene_direction(_story(), plan)
    scene = plan["scenes"][0]
    assert scene["ai_director_details"]["props"] == []
    assert scene["ai_director_details"]["background_details"] == []
    assert set(scene["ai_director_details"]["character_actions"]) == {"Maya", "Leo"}
    assert "omitted scene directives [1]" in capsys.readouterr().out
