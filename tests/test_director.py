from production.director import build_scene_plan


def test_director_builds_sequential_scene_frames():
    story = {
        "title": "Test story",
        "characters": [{"name": "Maya"}, {"name": "Leo"}],
        "scenes": [
            {"location": "Town School", "characters_present": ["Maya", "Leo"], "duration_seconds": 10},
            {"location": "Community Hall", "characters_present": ["Leo"], "duration_seconds": 8},
        ],
    }
    plan = build_scene_plan(story, fps=24)
    assert plan["scenes"][0]["start_frame"] == 1
    assert plan["scenes"][0]["end_frame"] == 240
    assert plan["scenes"][1]["start_frame"] == 241
    assert plan["frame_end"] == 432
    assert plan["estimated_duration_seconds"] == 18
    assert plan["render"]["resolution_y"] > plan["render"]["resolution_x"]


def test_test_mode_preserves_all_story_scene_durations():
    story = {
        "characters": [{"name": "Maya"}],
        "scenes": [
            {"characters_present": ["Maya"], "duration_seconds": 12},
            {"characters_present": ["Maya"], "duration_seconds": 14},
            {"characters_present": ["Maya"], "duration_seconds": 14},
        ],
    }
    plan = build_scene_plan(story, test_mode=True, fps=24)
    assert plan["fps"] == 2
    assert plan["frame_end"] == 80
    assert plan["estimated_duration_seconds"] == 40
    assert plan["scenes"][0]["end_frame"] == 24
    assert plan["scenes"][1]["start_frame"] == 25
    assert plan["render"]["resolution_x"] == 320
    assert plan["render"]["resolution_y"] == 568
    assert plan["render"]["engine"] == "BLENDER_EEVEE_NEXT"
    assert plan["scenes"][0]["shot_type"] == "wide_intro"
    assert plan["scenes"][1]["shot_type"] == "medium_close_up"


def test_director_rejects_unknown_character():
    story = {"characters": [{"name": "Maya"}], "scenes": [{"characters_present": ["Unknown"]}]}
    try:
        build_scene_plan(story)
    except ValueError as exc:
        assert "unknown" in str(exc).lower()
    else:
        raise AssertionError("unknown character should be rejected")



def test_director_uses_action_aware_shots_and_camera_moves():
    story = {
        "characters": [{"name": "Maya"}, {"name": "Leo"}],
        "scenes": [
            {"characters_present": ["Maya", "Leo"], "duration_seconds": 6,
             "visual_action": "Maya and Leo walk quickly toward the school"},
            {"characters_present": ["Maya", "Leo"], "duration_seconds": 7,
             "visual_action": "Leo points at the surprising announcement",
             "emotional_direction": "surprise"},
            {"characters_present": ["Maya"], "duration_seconds": 5,
             "location": "Classroom", "visual_action": "Maya reacts with worry"},
        ],
    }
    plan = build_scene_plan(story)
    assert plan["scenes"][0]["action_type"] == "walk"
    assert plan["scenes"][0]["shot_type"] == "wide_intro"
    assert plan["scenes"][1]["action_type"] == "point"
    assert plan["scenes"][1]["shot_type"] == "over_shoulder"
    assert plan["scenes"][2]["shot_type"] == "reaction_close_up"
    assert plan["scenes"][0]["camera_move"] == "tracking"
    assert plan["render"]["quality_profile"] == "production"
    assert plan["fps"] == 24


def test_director_supports_large_variable_cast_and_interiors():
    story = {
        "characters": [{"name": name} for name in ("A", "B", "C", "D", "E")],
        "scenes": [{
            "location": "Classroom",
            "characters_present": ["A", "B", "C", "D", "E"],
            "duration_seconds": 4,
        }],
    }
    plan = build_scene_plan(story)
    assert len(plan["scenes"][0]["characters"]) == 5
    assert plan["scenes"][0]["location"] == "Classroom"
    assert plan["scenes"][0]["camera_target"] == (0.0, 0.0, 1.8)


def test_scene_director_fills_missing_character_animation_cues():
    from agents.director_agent import _ensure_character_actions

    planned = {
        "action_type": "walk",
        "visual_action": "Maya and Leo hurry toward the school entrance",
        "characters": [{"character": "Maya"}, {"character": "Leo"}],
    }
    actions = _ensure_character_actions({"character_actions": {"Maya": "Maya walks toward the entrance"}}, planned)
    assert set(actions) == {"Maya", "Leo"}
    assert "walk" in actions["Leo"].lower()
    assert actions["Maya"] == "Maya walks toward the entrance"


def test_scene_director_rejects_actions_for_absent_characters():
    from agents.director_agent import _ensure_character_actions

    planned = {"action_type": "react", "characters": [{"character": "Maya"}]}
    actions = _ensure_character_actions({"character_actions": {"Stranger": "walks away"}}, planned)
    assert list(actions) == ["Maya"]
    assert "react" in actions["Maya"].lower()


def test_scene_director_asset_requirements_are_semantic_and_catalogue_checked():
    from agents.director_agent import _normalise_asset_requirements

    catalogue = {
        "props": {"smartphone": {}},
        "backgrounds": {"window": {}},
    }
    requirements = _normalise_asset_requirements([
        {"category": "prop", "description": "A readable smartphone in Maya's hand",
         "purpose": "The phone reveals the message", "preferred_catalogue_id": "smartphone",
         "required": True},
        {"category": "environment", "description": "A detailed school corridor",
         "purpose": "Establish the location", "preferred_catalogue_id": "not_real"},
        {"category": "unknown", "description": "Ignore this invalid category"},
        {"category": "animation", "description": "A natural walking cycle",
         "purpose": "Maya enters the classroom"},
    ], catalogue)

    assert len(requirements) == 3
    assert requirements[0]["preferred_catalogue_id"] == "smartphone"
    assert requirements[0]["required"] is True
    assert requirements[1]["preferred_catalogue_id"] is None
    assert requirements[2]["category"] == "animation"


def test_scene_director_staging_positions_only_include_present_characters():
    from agents.director_agent import _ensure_character_actions

    planned = {
        "characters": [{"character": "Maya"}, {"character": "Leo"}],
        "visual_action": "Maya reveals the letter while Leo watches.",
    }
    actions = _ensure_character_actions({"character_actions": {"Maya": "Maya unfolds the letter"}}, planned)

    assert set(actions) == {"Maya", "Leo"}
    assert actions["Maya"] == "Maya unfolds the letter"
    assert "watches" in actions["Leo"]
