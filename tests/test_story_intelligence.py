import json

from agents.research_agent import add_research_record, list_research_records
from agents.story_agent import generate_story, list_stories
from agents.story_checks import check_continuity
from agents.trend_agent import analyse_trends


def test_research_trends_and_story_are_persisted(tmp_path):
    db = str(tmp_path / "factory.sqlite3")
    add_research_record(
        db, source_name="manual observation", title="A surprising school secret",
        themes=["school mystery", "friendship"], views=1200,
        hook_pattern="unexpected_reveal", evidence_notes="Views copied from source page.",
    )
    records = list_research_records(db)
    assert len(records) == 1
    assert records[0]["themes"] == ["friendship", "school mystery"]

    report = analyse_trends(db)
    assert report["status"] == "ready"
    assert report["research_record_count"] == 1
    assert report["themes"][0]["theme"] in {"friendship", "school mystery"}
    assert report["themes"][0]["average_views"] == 1200

    result = generate_story(db, "a school project mix-up")
    assert result["script"]["scenes"]
    assert result["script"]["estimated_duration_seconds"] == 68
    assert result["continuity_errors"] == []
    assert check_continuity(result["script"]) == []
    assert len(list_stories(db)) == 1


def test_trend_analysis_does_not_invent_missing_metrics(tmp_path):
    db = str(tmp_path / "factory.sqlite3")
    add_research_record(db, source_name="manual", title="Town friends", themes=["friendship"])
    theme = analyse_trends(db)["themes"][0]
    assert theme["average_views"] is None
    assert theme["evidence_count"] == 0


def test_empty_research_is_reported_clearly(tmp_path):
    db = str(tmp_path / "empty.sqlite3")
    report = analyse_trends(db)
    assert report["status"] == "no_research_data"
    assert report["research_record_count"] == 0
    assert report["themes"] == []
    assert "verified research records" in report["recommendation"]


def test_story_is_narrated_and_uses_plot_specific_cast(tmp_path):
    db = str(tmp_path / "narrated.sqlite3")
    script = generate_story(db, "a community mystery")["script"]
    assert script["format"] == "narrated_in_this_town_story"
    assert len(script["characters"]) > 3
    assert len(script["scenes"]) >= 5
    assert all(scene["narration"].strip() for scene in script["scenes"])
    assert all(scene["visual_action"].strip() for scene in script["scenes"])
    dialogue_count = sum(len(scene["dialogue"]) for scene in script["scenes"])
    assert dialogue_count < len(script["scenes"]) * 2
    assert check_continuity(script) == []


def test_story_topics_select_different_story_worlds(tmp_path):
    db = str(tmp_path / "topic.sqlite3")
    bakery = generate_story(db, "a mysterious midnight bakery")["script"]
    school = generate_story(db, "a school secret")["script"]
    assert bakery["title"] == "The Bakery That Opened After Midnight"
    assert school["title"] == "The Girl Who Was Secretly Rich"


def test_research_rejects_negative_metrics(tmp_path):
    db = str(tmp_path / "factory.sqlite3")
    try:
        add_research_record(db, source_name="manual", title="Example", views=-1)
    except ValueError as exc:
        assert "cannot be negative" in str(exc)
    else:
        raise AssertionError("negative metrics should be rejected")
