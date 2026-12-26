from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any

from database.database import connect
from agents.research_agent import initialize_research_storage
from agents.story_checks import check_continuity, originality_score
from agents.story_normalizer import normalise_story_cast
from agents.groq_client import chat_json


# Each blueprint is a complete narrated episode. The cast belongs to the plot:
# stories are not forced into a fixed trio, and dialogue is optional scene by scene.
STORY_BLUEPRINTS: list[dict[str, Any]] = [
    {
        "title": "The Girl Who Was Secretly Rich",
        "hook": "Everyone at Westbrook High thought Emily was just an ordinary new student. Then a limousine arrived to pick her up.",
        "summary": "A quiet student is judged after arriving at school in a limousine. A classmate follows her and discovers the real reason she has kept her family wealth private.",
        "characters": [
            {"name": "Emily", "personality": "kind, private and determined", "role": "new student hiding her family's wealth"},
            {"name": "Sophia", "personality": "popular, curious and quick to judge", "role": "student who investigates Emily"},
            {"name": "Jade", "personality": "loyal and observant", "role": "Sophia's friend who questions the rumours"},
            {"name": "Mr Carter", "personality": "patient and thoughtful", "role": "school principal"},
            {"name": "Mrs Brooks", "personality": "warm and generous", "role": "Emily's mother"},
            {"name": "Noah", "personality": "cheerful and shy", "role": "child Emily helps at the community centre"},
            {"name": "Students", "personality": "curious and easily influenced", "role": "Westbrook High students"},
        ],
        "scenes": [
            ("Hook", "Westbrook High entrance", ["Emily", "Students"], 10, "curiosity",
             "At Westbrook High, everyone seemed to care about money. Students compared designer bags, talked about huge houses and judged one another by what they owned. So when Emily arrived wearing simple clothes and carrying an old backpack, nobody paid much attention to her.",
             "Wide view of a busy school entrance; students show off accessories while Emily walks in quietly with a worn backpack.",
             []),
            ("The Limousine", "Westbrook High entrance", ["Emily", "Sophia", "Jade", "Students"], 11, "shock",
             "That changed on Monday. A long black limousine pulled up outside the school, and the driver stepped out to open the door for Emily. Within seconds, every student was staring. Sophia, the most popular girl in school, was sure Emily had been hiding something.",
             "A limousine stops beside the school gates. Students turn, point and whisper as Emily steps out; Sophia watches in disbelief.",
             [{"character": "Sophia", "line": "Wait. That limousine came for Emily? I thought she was new and had nothing!"}]),
            ("The Follow", "Maple Street", ["Emily", "Sophia"], 12, "suspense",
             "Sophia couldn't let it go. After school, she followed Emily through town, expecting to find a mansion behind tall gates. Instead, Emily stopped at a small community centre and hurried inside.",
             "Sophia follows at a distance along a colourful street; Emily enters a modest community centre while Sophia peeks through the doorway.",
             []),
            ("The Real Secret", "Community Hall", ["Emily", "Noah", "Mrs Brooks", "Sophia"], 12, "emotion",
             "Inside, Emily was helping children with their homework. A little boy named Noah ran over to show her a drawing. Then Emily's mother arrived with an old family photograph. Sophia overheard them talking: Emily's grandfather had left the family a successful company, but Emily had asked them not to tell anyone at school. She wanted friends who liked her for who she was.",
             "Emily helps children at tables; Noah proudly shows his drawing. Mrs Brooks gives Emily a framed photograph. Sophia watches quietly from the doorway.",
             [{"character": "Emily", "line": "I don't want people treating me differently just because of my family's money."},
              {"character": "Mrs Brooks", "line": "Your grandfather would be proud that you care about people, not appearances."}]),
            ("The Announcement", "Town School", ["Mr Carter", "Emily", "Sophia", "Jade", "Students"], 12, "surprise",
             "The next morning, Principal Carter announced that an anonymous donation had saved the school's music programme. The school erupted in cheers. Then he explained that the donation had come from Emily's family, at Emily's request. She had asked them to help because music lessons had changed her own life.",
             "The principal speaks on the school stage; students react with surprise and applause. Emily looks embarrassed as Sophia and Jade turn toward her.",
             [{"character": "Mr Carter", "line": "This gift means every student can continue learning music, regardless of what their family can afford."}]),
            ("A Different Kind of Popular", "Community Hall", ["Emily", "Sophia", "Jade", "Noah"], 11, "warm",
             "Sophia finally approached Emily and admitted she had judged her too quickly. The following weekend, Sophia and Jade joined Emily at the community centre. For the first time, the students who once competed over expensive things were working together to help their town. And Emily discovered she had made the kind of friends she had wanted all along.",
             "Sophia apologises; Emily welcomes her. The group helps children paint a mural and arrange books at the centre. End on a cheerful wide shot.",
             [{"character": "Sophia", "line": "I thought your money was the interesting thing about you. I was wrong."},
              {"character": "Emily", "line": "I'm glad you came. We could use another pair of hands."}]),
        ],
        "ending": "People should be valued for who they are, not what they own.",
    },
    {
        "title": "The Bakery That Opened After Midnight",
        "hook": "Every night, the old bakery on Willow Street lit up at exactly midnight—even though its owner had been gone for years.",
        "summary": "Three neighbours investigate a mysterious bakery and discover a family promise that could save a beloved town tradition.",
        "characters": [
            {"name": "Ava", "personality": "brave and curious", "role": "teen who notices the nightly lights"},
            {"name": "Ben", "personality": "funny but cautious", "role": "Ava's neighbour"},
            {"name": "Mrs Lane", "personality": "reserved and hardworking", "role": "new caretaker of the bakery"},
            {"name": "Mr Ellis", "personality": "kind and nostalgic", "role": "retired baker who knows the truth"},
            {"name": "Milo", "personality": "energetic and helpful", "role": "young child in the neighbourhood"},
        ],
        "scenes": [
            ("The Midnight Lights", "Willow Street", ["Ava", "Ben"], 10, "mystery",
             "For years, the bakery on Willow Street had been closed. Its owner had moved away, the sign was faded and weeds covered the front steps. But every night at midnight, warm golden light appeared behind its windows. Ava noticed it first, and soon Ben was watching too.",
             "Quiet town street at night; the bakery windows suddenly glow while Ava and Ben watch from across the road.",
             []),
            ("A Strange Delivery", "Willow Street", ["Ava", "Ben", "Mrs Lane"], 11, "suspense",
             "One evening, a delivery van stopped outside. A woman carried flour and fruit into the bakery, then locked the door. Ava and Ben recognised her as Mrs Lane, who had recently moved into town. They wondered why she was working in a building everyone believed was abandoned.",
             "Van unloads flour sacks and fruit crates; Mrs Lane unlocks the bakery and disappears inside as the friends exchange looks.",
             [{"character": "Ben", "line": "An abandoned bakery doesn't usually order this much flour."}]),
            ("Inside the Bakery", "Town Bakery", ["Ava", "Ben", "Mrs Lane"], 12, "discovery",
             "The next afternoon, the friends knocked on the door. Mrs Lane opened it, covered in flour. At first she was annoyed, but when Ava explained the lights, she invited them inside. The ovens were old, the shelves were empty and a handwritten recipe book sat beside the counter.",
             "Reveal a cosy bakery interior with flour-covered counters, old ovens and a handwritten recipe book.",
             [{"character": "Mrs Lane", "line": "I'm not hiding anything. I'm trying to bring this place back to life."}]),
            ("The Promise", "Town Bakery", ["Mrs Lane", "Mr Ellis", "Ava", "Ben"], 12, "emotional",
             "Mrs Lane explained that the bakery had belonged to her grandfather, who once gave free bread to families going through difficult times. Before he passed away, she promised to reopen it. But the repairs were expensive, and she had been baking at night while saving every coin. Mr Ellis, the retired baker, arrived and recognised the recipe book immediately.",
             "Mr Ellis gently opens the old recipe book; a faded photograph shows him and Mrs Lane's grandfather baking together.",
             [{"character": "Mr Ellis", "line": "Your grandfather helped this whole street. We won't let his bakery disappear."}]),
            ("The Town Comes Together", "Town Square", ["Ava", "Ben", "Mrs Lane", "Mr Ellis", "Milo"], 12, "hope",
             "Ava and Ben told the neighbours what was happening. By Saturday, people had arrived with paint, tools and ingredients. Milo made a bright sign for the window. The bakery was finally ready to open—but Mrs Lane had one last surprise.",
             "Montage of neighbours painting, fixing shelves, cleaning windows and hanging Milo's colourful sign.",
             []),
            ("The First Loaf", "Town Bakery", ["Ava", "Ben", "Mrs Lane", "Mr Ellis", "Milo"], 11, "joy",
             "At midnight, the ovens glowed again. Mrs Lane pulled out the first fresh loaf and placed it on the counter. A small note beside it read: 'The first loaf is always for someone who needs it.' The neighbours cheered as the bakery opened its doors once more. The mystery had never been about a ghost. It was about a promise the whole town helped keep.",
             "Fresh bread comes from the oven; Mrs Lane shares the first loaf with a neighbour, and the street fills with warm light.",
             [{"character": "Ava", "line": "So that's why the lights came on every night."},
              {"character": "Mrs Lane", "line": "Some promises are worth staying up for."}]),
        ],
        "ending": "A community becomes stronger when people show up for one another.",
    },
    {
        "title": "The New Neighbour Nobody Trusted",
        "hook": "When a stranger moved into the biggest house in town, strange things began disappearing—and everyone blamed him.",
        "summary": "A new neighbour is blamed for a string of missing items, until a young resident uncovers the surprising cause and helps the town make things right.",
        "characters": [
            {"name": "Lily", "personality": "observant and fair-minded", "role": "young neighbour who investigates"},
            {"name": "Ethan", "personality": "confident and impulsive", "role": "Lily's friend who spreads the suspicion"},
            {"name": "Mr Reed", "personality": "quiet and considerate", "role": "new neighbour"},
            {"name": "Mrs Patel", "personality": "organised and outspoken", "role": "resident whose parcel goes missing"},
            {"name": "Officer James", "personality": "calm and practical", "role": "community officer"},
            {"name": "Ruby", "personality": "playful and curious", "role": "child who has noticed something"},
        ],
        "scenes": [
            ("A Suspicious Arrival", "Maple Street", ["Lily", "Ethan", "Mr Reed"], 10, "curiosity",
             "The biggest house on Maple Street had stood empty for months. Then Mr Reed moved in with boxes, plants and a very large locked cabinet. He barely spoke to anyone, so the neighbours quickly decided he was strange.",
             "Moving van arrives at a large house; Mr Reed carries a locked cabinet indoors as neighbours watch from their gardens.",
             []),
            ("Things Go Missing", "Town Square", ["Lily", "Ethan", "Mrs Patel", "Ruby"], 11, "tension",
             "That week, a parcel vanished from Mrs Patel's porch. Then a garden tool disappeared, followed by a bicycle bell. Ethan was convinced the new neighbour was responsible. Soon, the whole street was whispering about Mr Reed.",
             "Residents search porches and gardens; Ethan points toward Mr Reed's house while neighbours whisper.",
             [{"character": "Ethan", "line": "He arrived, and suddenly everyone's things started disappearing. It's obvious!"}]),
            ("A Different Clue", "Maple Street", ["Lily", "Ruby"], 12, "investigation",
             "Lily wasn't convinced. Ruby told her she had seen something rolling down the street after dark. The friends checked the pavement and found tiny muddy tracks leading away from the houses—not toward Mr Reed's garden.",
             "Lily and Ruby crouch beside muddy tracks near a hedge; a small wheel mark crosses the pavement.",
             [{"character": "Lily", "line": "If Mr Reed took everything, why do the tracks lead away from his house?"}]),
            ("The Truth", "Community Hall", ["Lily", "Ruby", "Mr Reed", "Officer James"], 12, "reveal",
             "They followed the tracks to an old storage shed behind the community hall. Inside, they found the missing items stacked neatly beside a little cart. A friendly stray dog had been collecting anything left outside and dragging it to its hiding place. Mr Reed had been quietly feeding the dog and trying to find its owner.",
             "Reveal a small dog beside a cart and the missing objects in the shed; Mr Reed arrives carrying a bowl of food.",
             [{"character": "Mr Reed", "line": "I didn't want the dog to get into trouble. I've been trying to earn its trust."}]),
            ("An Apology", "Town Square", ["Ethan", "Mr Reed", "Mrs Patel", "Officer James", "Lily"], 12, "relief",
             "Officer James helped return every missing item. Ethan realised he had accused Mr Reed without a single piece of proof. In front of the neighbours, he apologised. Mrs Patel offered to help find the dog a safe home.",
             "Neighbours receive their belongings; Ethan apologises to Mr Reed while Mrs Patel kneels to greet the dog.",
             [{"character": "Ethan", "line": "I'm sorry. I decided who you were before I even spoke to you."}]),
            ("A New Member of Town", "Maple Street", ["Lily", "Ethan", "Mr Reed", "Ruby", "Mrs Patel"], 11, "warm",
             "A week later, the dog had a name, a new home and a little bed outside Mr Reed's house. The neighbours now visited him instead of whispering about him. The biggest mystery on Maple Street had been solved, and the town had learned not to turn a guess into a verdict.",
             "The dog rests in a new bed as neighbours gather outside Mr Reed's home; finish with a warm town-wide shot.",
             [{"character": "Lily", "line": "Turns out the real problem was how quickly we judged someone."}]),
        ],
        "ending": "Never mistake a rumour for proof, and give people a chance to be known.",
    },
]


def _select_blueprint(topic: str, previous: list[dict[str, str]]) -> dict[str, Any]:
    """Select a topic-relevant episode, avoiding immediate repeats where possible."""
    normalized = topic.lower()
    if any(word in normalized for word in ("bakery", "bread", "midnight", "shop")):
        return STORY_BLUEPRINTS[1]
    if any(word in normalized for word in ("neighbour", "neighbor", "missing", "mystery", "rumour", "rumor")):
        return STORY_BLUEPRINTS[2]
    if any(word in normalized for word in ("school", "rich", "student", "limousine", "secret")):
        return STORY_BLUEPRINTS[0]
    recent_titles = {item.get("title", "") for item in previous[:3]}
    available = [item for item in STORY_BLUEPRINTS if item["title"] not in recent_titles]
    pool = available or STORY_BLUEPRINTS
    digest = hashlib.sha256(topic.encode("utf-8")).hexdigest()
    return pool[int(digest[:8], 16) % len(pool)]


def _make_script(topic: str, blueprint: dict[str, Any], trend_context: list[str]) -> dict[str, Any]:
    scenes = []
    for index, (beat, location, cast, duration, emotion, narration, action, dialogue) in enumerate(blueprint["scenes"], start=1):
        scenes.append({
            "scene_number": index,
            "beat": beat,
            "location": location,
            "characters_present": cast,
            "duration_seconds": duration,
            "emotional_direction": emotion,
            "narration": narration,
            "visual_action": action,
            "dialogue": dialogue,
            "sound_effect_instruction": "Use scene-appropriate ambience and subtle licensed effects; narration remains clear and foregrounded.",
            "caption_text": narration,
        })
    return {
        "title": blueprint["title"],
        "topic": topic,
        "format": "narrated_in_this_town_story",
        "storytelling_style": "Narration carries the plot; characters visually act out each narrated event. Dialogue is selective and supports key moments.",
        "hook": blueprint["hook"],
        "summary": blueprint["summary"],
        "trend_context": trend_context,
        "characters": blueprint["characters"],
        "scenes": scenes,
        "ending": blueprint["ending"],
        "estimated_duration_seconds": sum(scene["duration_seconds"] for scene in scenes),
        "generation_method": "narrative_episode_blueprints_v3",
        "review_note": "Narrated episode draft with plot-specific cast, visual staging and selective dialogue.",
    }


def _generate_ai_script(topic: str, trend_context: list[str]) -> dict[str, Any]:
    """Generate a fresh narrated episode with Groq instead of selecting a fixed blueprint."""
    system_prompt = (
        "You are the lead story writer for In This Town, a polished Roblox-style animated "
        "town-story channel. Create original, coherent, emotionally engaging stories. "
        "Narration must carry the plot and describe events as they unfold; dialogue is "
        "selective and must never dominate. Use a plot-appropriate variable cast, not a "
        "fixed number of characters. Every scene must be visually stageable in a 3D town. "
        "Return only one valid JSON object matching the requested schema."
    )
    schema = {
        "title": "string",
        "topic": "string",
        "format": "narrated_in_this_town_story",
        "storytelling_style": "Narration carries the plot; dialogue is selective.",
        "hook": "A compelling opening hook.",
        "summary": "A concise story summary.",
        "characters": [{"name": "string", "personality": "string", "role": "string"}],
        "scenes": [{
            "scene_number": 1,
            "beat": "string",
            "location": "string",
            "characters_present": ["character name"],
            "duration_seconds": 10,
            "emotional_direction": "string",
            "narration": "Several sentences that advance the plot.",
            "visual_action": "Specific visible actions, staging, props and environment.",
            "dialogue": [{"character": "character name", "line": "short purposeful line"}],
            "sound_effect_instruction": "Subtle scene ambience; narration stays foregrounded.",
            "caption_text": "Narration text for captions."
        }],
        "ending": "A satisfying resolution and meaningful takeaway."
    }
    user_prompt = (
        f"Create a completely original In This Town episode about: {topic!r}. "
        "Write 5 to 9 scenes, usually 8 to 14 seconds each. Include a strong hook, "
        "clear cause and effect, escalating complications, a reveal or meaningful turn, "
        "and a satisfying ending. Make the cast only as large as the plot needs. "
        "Keep dialogue sparse (usually 0-1 short lines per scene); narration should "
        "carry most of the story. Make each visual_action concrete enough for a 3D "
        "animation system to stage. Use consistent character names and locations. "
        "Do not copy existing story templates. If useful, consider these broad trend "
        f"themes without forcing them: {json.dumps(trend_context)}. "
        f"Return JSON matching this shape: {json.dumps(schema)}"
    )
    result = chat_json(system_prompt, user_prompt, max_tokens=7000)
    result["topic"] = topic
    result["format"] = "narrated_in_this_town_story"
    result["storytelling_style"] = (
        "Narration carries the plot; characters visually act out events. "
        "Dialogue is selective and supports key moments."
    )
    result["generation_method"] = "groq_llm"
    result = normalise_story_cast(result)
    result["trend_context"] = trend_context
    for index, scene in enumerate(result.get("scenes", []), start=1):
        scene["scene_number"] = index
        scene.setdefault("dialogue", [])
        scene.setdefault("sound_effect_instruction", "Subtle scene ambience; narration remains clear and foregrounded.")
        scene["caption_text"] = scene.get("caption_text") or scene.get("narration", "")
    result["estimated_duration_seconds"] = sum(
        max(3, int(scene.get("duration_seconds", 10))) for scene in result.get("scenes", [])
    )
    return result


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
    if os.getenv("GROQ_API", "").strip():
        # If the API is configured, fail clearly on provider errors rather than
        # silently reverting to a repeated hardcoded story.
        script = _generate_ai_script(topic, trend_context)
    else:
        # Offline mode keeps unit tests and local development usable without credentials.
        blueprint = _select_blueprint(topic, previous)
        script = _make_script(topic, blueprint, trend_context)
    score = originality_score(script["title"], script["summary"], previous)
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
