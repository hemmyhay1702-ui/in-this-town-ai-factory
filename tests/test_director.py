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
    assert plan["scenes"][1]["shot_type"] == "medium_two_shot"


def test_director_rejects_unknown_character():
    story = {"characters": [{"name": "Maya"}], "scenes": [{"characters_present": ["Unknown"]}]}
    try:
        build_scene_plan(story)
    except ValueError as exc:
        assert "unknown" in str(exc).lower()
    else:
        raise AssertionError("unknown character should be rejected")
