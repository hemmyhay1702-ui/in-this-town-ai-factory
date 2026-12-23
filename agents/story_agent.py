from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from database.database import connect
from agents.research_agent import initialize_research_storage
from agents.story_checks import check_continuity, originality_score


STORY_BLUEPRINTS = [
    {
        "title": "The Secret Behind the School Notice",
        "hook": "Everyone thought the new school notice was a warning—but it revealed a secret no one expected.",
        "conflict": "A rumour spreads after a mysterious notice appears at school.",
        "reveal": "The notice is an invitation to a student-led community project, and the rumour began with a misunderstood draft.",
        "lesson": "Ask questions before treating a rumour as fact.",
    },
    {
        "title": "The Missing Key at Maple Street",
        "hook": "One missing key brought the whole neighbourhood together.",
        "conflict": "A family believes a neighbour has taken a key needed for an important event.",
        "reveal": "The key was safely kept with a labelled package after being found near the community hall.",
        "lesson": "Clear communication can prevent a small mix-up from becoming a big argument.",
    },
    {
        "title": "The New Student's Unexpected Idea",
        "hook": "The quietest student in town had the idea that changed the school fair.",
        "conflict": "Two friends disagree about how to save a school event after their main plan fails.",
        "reveal": "A new student suggests combining both ideas, giving everyone a useful role.",
        "lesson": "Listening to different perspectives can lead to better teamwork.",
    },
]


def _make_script(topic: str, blueprint: dict[str, str], trend_context: list[str]) -> dict[str, Any]:
    names = ["Maya", "Leo", "Nia"]
    locations = ["Maple Street", "Town School", "Community Hall", "Town Square", "Town School"]
    beats = [
        ("Hook", "A surprising discovery starts the story."),
        ("Setup", "The characters explain what they know and what they need."),
        ("Conflict", blueprint["conflict"]),
        ("Reveal", blueprint["reveal"]),
        ("Resolution", blueprint["lesson"]),
    ]
    scenes = []
    for index, (beat, event) in enumerate(beats, start=1):
        speaker = names[(index - 1) % len(names)]
        other = names[index % len(names)]
        scenes.append({
            "scene_number": index,
            "beat": beat,
            "location": locations[index - 1],
            "characters_present": names if index in (1, 5) else [speaker, other],
            "duration_seconds": 12 if index == 1 else 14,
            "emotional_direction": ["curiosity", "uncertainty", "tension", "surprise", "relief"][index - 1],
            "visual_action": event,
            "dialogue": [
                {"character": speaker, "line": blueprint["hook"] if index == 1 else event},
                {"character": other, "line": "Let's find out what really happened before we decide." if index in (2, 3) else "That makes much more sense now."},
            ],
            "sound_effect_instruction": "Use a subtle, licensed transition or ambience cue; do not use unlicensed music.",
            "caption_text": event,
        })
    summary = f"In a fictional town, Maya, Leo and Nia investigate a misunderstanding about {topic}. Their search uncovers the truth and helps the neighbours work together."
    return {
        "title": blueprint["title"],
        "topic": topic,
        "hook": blueprint["hook"],
        "summary": summary,
        "trend_context": trend_context,
        "characters": [
            {"name": "Maya", "personality": "curious and thoughtful", "role": "asks careful questions"},
            {"name": "Leo", "personality": "energetic and loyal", "role": "helps investigate"},
            {"name": "Nia", "personality": "creative and calm", "role": "offers a fresh perspective"},
        ],
        "scenes": scenes,
        "ending": blueprint["lesson"],
        "estimated_duration_seconds": sum(s["duration_seconds"] for s in scenes),
        "generation_method": "local_rule_based_v1",
        "review_note": "Review dialogue and originality before production; this baseline engine does not use a language model.",
    }


def generate_story(database_path: str, topic: str = "a neighbourhood misunderstanding") -> dict[str, Any]:
    topic = topic.strip()
    if not topic:
        raise ValueError("topic cannot be empty")
    initialize_research_storage(database_path)
    with connect(database_path) as db:
        old = db.execute("SELECT title, summary FROM stories ORDER BY created_at DESC").fetchall()
        report_row = db.execute("SELECT report_json FROM trend_reports ORDER BY id DESC LIMIT 1").fetchone()
    previous = [dict(row) for row in old]
    trends = json.loads(report_row["report_json"]) if report_row else {}
    trend_context = [item["theme"] for item in trends.get("themes", [])[:3]]
    candidates = []
    for blueprint in STORY_BLUEPRINTS:
        script = _make_script(topic, blueprint, trend_context)
        candidates.append((originality_score(script["title"], script["summary"], previous), script))
    score, script = max(candidates, key=lambda item: item[0])
    errors = check_continuity(script)
    if errors:
        raise ValueError("Generated story failed continuity checks: " + "; ".join(errors))
    story_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with connect(database_path) as db:
        db.execute(
            "INSERT INTO stories (id, title, topic, summary, script_json, originality_score, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (story_id, script["title"], topic, script["summary"], json.dumps(script, sort_keys=True), score, created_at),
        )
    return {"id": story_id, "created_at": created_at, "originality_score": score, "continuity_errors": [], "script": script}


def list_stories(database_path: str, limit: int = 50) -> list[dict[str, Any]]:
    initialize_research_storage(database_path)
    with connect(database_path) as db:
        rows = db.execute("SELECT id, title, topic, summary, originality_score, created_at FROM stories ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]
