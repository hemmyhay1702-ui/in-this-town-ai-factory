from __future__ import annotations

from typing import Any


_GROUP_ALIASES = {
    "crowd", "townspeople", "random townspeople", "students", "the students",
    "neighbours", "neighbors", "residents", "villagers", "bystanders",
    "people", "everyone", "onlookers", "classmates",
}


def normalise_story_cast(script: dict[str, Any]) -> dict[str, Any]:
    """Make the cast authoritative and reconcile scene/dialogue references.

    Named characters omitted from the cast are added as supporting cast members.
    Generic crowd labels are unified as one explicitly declared background group.
    """
    raw_characters = script.get("characters")
    if not isinstance(raw_characters, list):
        raw_characters = []
    characters: list[dict[str, str]] = []
    by_key: dict[str, str] = {}

    for raw in raw_characters:
        if isinstance(raw, str):
            name, personality, role = raw.strip(), "supporting character", "story character"
        elif isinstance(raw, dict):
            name = str(raw.get("name", "")).strip()
            personality = str(raw.get("personality", "supporting character")).strip()
            role = str(raw.get("role", "story character")).strip()
        else:
            continue
        key = " ".join(name.split()).casefold()
        if not key or key in by_key:
            continue
        canonical = " ".join(name.split())
        by_key[key] = canonical
        characters.append({"name": canonical, "personality": personality, "role": role})

    def canonicalise(raw_name: Any) -> str | None:
        if not isinstance(raw_name, str) or not raw_name.strip():
            return None
        cleaned = " ".join(raw_name.split())
        key = cleaned.casefold()
        if key in _GROUP_ALIASES:
            crowd_key = "town crowd"
            if crowd_key not in by_key:
                by_key[crowd_key] = "Town Crowd"
                characters.append({
                    "name": "Town Crowd",
                    "personality": "varied background reactions",
                    "role": "non-speaking background townspeople, students or bystanders",
                })
            return "Town Crowd"
        if key in by_key:
            return by_key[key]
        # A named person referenced in a scene or dialogue must be part of the
        # cast so the renderer can create and track that character consistently.
        by_key[key] = cleaned
        characters.append({
            "name": cleaned,
            "personality": "supporting character",
            "role": "supporting character referenced by the generated scene plan",
        })
        return cleaned

    scenes = script.get("scenes")
    if not isinstance(scenes, list):
        scenes = []
    for scene in scenes:
        if not isinstance(scene, dict):
            continue
        present = scene.get("characters_present", [])
        if not isinstance(present, list):
            present = [present] if isinstance(present, str) else []
        normalised_present = []
        for name in present:
            canonical = canonicalise(name)
            if canonical and canonical not in normalised_present:
                normalised_present.append(canonical)
        scene["characters_present"] = normalised_present

        dialogue = scene.get("dialogue", [])
        if not isinstance(dialogue, list):
            dialogue = []
        normalised_dialogue = []
        for line in dialogue:
            if not isinstance(line, dict):
                continue
            canonical = canonicalise(line.get("character"))
            text = line.get("line")
            if canonical and isinstance(text, str) and text.strip():
                normalised_dialogue.append({"character": canonical, "line": text.strip()})
                if canonical not in normalised_present:
                    normalised_present.append(canonical)
        scene["dialogue"] = normalised_dialogue

    script["characters"] = characters
    script["scenes"] = scenes
    if not str(script.get("title", "")).strip():
        script["title"] = "A New Story in Town"
    if not str(script.get("summary", "")).strip():
        first = scenes[0] if scenes else {}
        script["summary"] = str(first.get("narration") or first.get("visual_action") or "A new story unfolds in town.")
    if not str(script.get("hook", "")).strip():
        first = scenes[0] if scenes else {}
        script["hook"] = str(first.get("narration") or "Something unexpected was about to happen in town.")
    if not str(script.get("ending", "")).strip():
        last = scenes[-1] if scenes else {}
        script["ending"] = str(last.get("narration") or "The town learned something important.")
    return script
