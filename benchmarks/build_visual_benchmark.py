from __future__ import annotations

import json
from pathlib import Path

from production.director import build_scene_plan


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "benchmarks" / "visual_benchmark_plan.json"


def main() -> None:
    story = {
        "title": "In This Town Visual Benchmark",
        "characters": [
            {"name": "Maya", "description": "teal jacket, dark side-swept hair"},
            {"name": "Leo", "description": "orange hoodie, brown textured hair"},
            {"name": "Nia", "description": "purple outfit, tied-back hair"},
        ],
        "scenes": [
            {"location":"Classroom","characters_present":["Maya","Leo"],"duration_seconds":4,
             "beat":"Establish the classroom and a discovery",
             "visual_action":"Maya notices a note beside Leo's open school bag",
             "emotional_direction":"curiosity","caption_text":"A strange note appeared."},
            {"location":"Town Square","characters_present":["Maya","Leo","Nia"],"duration_seconds":4,
             "beat":"A public reveal","visual_action":"Nia holds up a phone while Maya and Leo react",
             "emotional_direction":"surprise","caption_text":"Everyone saw the message."},
            {"location":"Living Room","characters_present":["Maya","Nia"],"duration_seconds":4,
             "beat":"A warm resolution","visual_action":"Maya offers Nia a bouquet beside a small celebration cake",
             "emotional_direction":"relief","caption_text":"The truth brought them together."}
        ]
    }
    plan = build_scene_plan(story, test_mode=True)
    details = [
        {"props":["book_stack","school_bag","envelope"],
         "background_details":["wall_poster","window","lockers"],
         "character_actions":{"Maya":"leans toward the note and points at it",
                              "Leo":"looks down at the note with a worried expression"},
         "lighting_mood":"daylight",
         "composition":"Desk and note in foreground; two characters framed waist-up; classroom depth behind.",
         "director_notes":"Keep the note visible between Maya and Leo."},
        {"props":["smartphone","parcel"],
         "background_details":["street_lamp","potted_plant","notice_board"],
         "character_actions":{"Nia":"raises the smartphone for the others to see",
                              "Maya":"turns toward the screen in surprise",
                              "Leo":"takes one step back and looks at the screen"},
         "lighting_mood":"dramatic",
         "composition":"Phone readable in the midground; three-character triangle; town square landmarks behind.",
         "director_notes":"Keep all three faces unobstructed."},
        {"props":["bouquet","cake"],
         "background_details":["window","potted_plant","bunting"],
         "character_actions":{"Maya":"offers the bouquet with both hands",
                              "Nia":"accepts the flowers and smiles"},
         "lighting_mood":"warm",
         "composition":"Bouquet between the two characters; cosy living-room background; medium two-shot.",
         "director_notes":"Hold the warm expression for the end of the scene."}
    ]
    for scene, scene_details in zip(plan["scenes"], details):
        scene["ai_director_details"] = {**scene_details, "applied_by_blender": False}
    plan["scene_direction_method"] = "benchmark_fixture"
    plan["visual_asset_catalog_version"] = 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(f"Created visual benchmark: {OUTPUT}")


if __name__ == "__main__":
    main()
