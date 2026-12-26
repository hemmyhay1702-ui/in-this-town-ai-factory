# In This Town AI Factory

An offline-capable, cloud-executed foundation for original Roblox-inspired animated storytelling Shorts. Development follows the master technical blueprint in tested phases.

## Phase 1 — Repository and cloud foundation

Completed: Python configuration, structured logging, SQLite persistence, basic orchestration and job tracking, automated tests, and a GitHub Actions smoke workflow. GitHub-hosted runners are ephemeral; workflow artifacts are retained for 30 days and are not permanent database hosting.

## Phase 2 — Story intelligence

The current Phase 2 baseline includes:

- **Research storage:** SQLite records for video references, publication details, available metrics, themes, hook patterns and notes. Research is entered explicitly; the system does not invent references or metrics.
- **Trend analysis:** ranks themes by frequency and recorded view evidence. Reports explicitly say `no_research_data` when the database has no records instead of leaving the absence unexplained.
- **Structured story generation:** creates a story package with title, hook, summary, recurring character descriptions, five scene beats, varied dialogue, emotional direction, sound-effect guidance, estimated duration and captions.
- **Originality check:** compares a new title/summary with stored stories using token-set similarity.
- **Continuity check:** validates unique character names, sequential scene numbering, known scene characters, locations and dialogue.
- **Persistence:** saves generated scripts and scene breakdowns to SQLite.

**Important limitation:** `local_rule_based_v2` is still a deterministic offline baseline, not a language-model-powered creative agent. Trend scores are based only on real research records entered into the database. The system does not automatically crawl YouTube or fabricate trend evidence.

## Requirements

- Python 3.11+
- Git
- GitHub Actions for hosted CI

## Quick start

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m orchestrator.manager --config config/settings.yaml
```

Run the Phase 2 story-intelligence pipeline:

```bash
python -m agents.phase2_cli --db data/in_this_town.sqlite3 --topic "a school fair misunderstanding"
```

The command analyses research already stored in the selected database, generates a story, runs continuity checks, and saves the story and scene breakdown. With no research records, the trend report clearly says that verified research must be added; no trends are invented.

## Adding research records

Use the Python API:

```python
from agents.research_agent import add_research_record

add_research_record(
    "data/in_this_town.sqlite3",
    source_name="manual observation",
    source_url="https://www.youtube.com/watch?v=YOUR_REFERENCE_ID",
    title="Example reference title",
    views=12500,  # only enter a metric verified from the source
    themes=["school mystery", "friendship"],
    hook_pattern="unexpected reveal",
    evidence_notes="Record where and when the metric was observed.",
)
```

Only enter real, checked references and metrics. The research agent stores observations; it does not currently crawl YouTube automatically.

## Architecture

- orchestrator/: orchestration entry point and persistent job state transitions.
- database/: SQLite connection setup and job data model.
- agents/research_agent.py: research-record storage.
- agents/trend_agent.py: evidence-aware theme and hook analysis.
- agents/story_agent.py: structured local story generation and persistence.
- agents/story_checks.py: originality similarity and continuity validation.
- agents/phase2_cli.py: command-line Phase 2 run.
- production/: visual scene planning and Blender rendering.
- tests/: automated tests using temporary SQLite databases.
- .github/workflows/: Phase 1 foundation, Phase 2 story intelligence and Phase 3 visual production workflows.

## GitHub Actions

The Phase 1 workflow tests the foundation and uploads its SQLite database as an artifact. The Phase 2 workflow runs all tests, generates a sample story on GitHub-hosted infrastructure, and uploads the demo database. Artifacts are retained for 30 days.

## Visual direction and benchmark

The AI Scene Director now returns catalogue-backed prop and background IDs, per-character actions, lighting mood, composition guidance and continuity notes. Blender resolves those IDs into visible scene objects, applies per-character action cues and lighting changes, and records consumption counts in the render manifest. See `assets/asset_catalog.json` for the current procedural asset catalogue.

The repeatable benchmark is documented in [benchmarks/VISUAL_BENCHMARK.md](benchmarks/VISUAL_BENCHMARK.md). It renders three controlled scenes covering classroom, town-square and living-room staging. The benchmark verifies that Blender consumed director details; a human visual review still decides whether the final look is good enough.

**Asset status:** catalogue entries currently create procedural prototype props and set dressing. External production-grade character/environment assets have not yet been downloaded or integrated.

## Phase 3 — Visual production

Phase 3 now converts all five story scenes into a continuous timed sequence. Test mode reduces resolution and frame rate to keep CI manageable, but it no longer truncates scenes to one second. The current sample story is 68 seconds, so the smoke render validates a 68-second MP4 at 2 FPS and 240×426.

The Blender scene includes reusable coloured characters, facial features, a town set, scene-specific camera framing, character movement and caption overlays. The render manifest records the planned and encoded duration, scene count, frame count, resolution and renderer. The workflow checks that the encoded MP4 duration matches the complete story timeline.

Run the director locally:

```python
import json
from agents.director_agent import create_visual_plan

with open("story.json", encoding="utf-8") as handle:
    story = json.load(handle)["story"]["script"]
create_visual_plan(story, "data/scene-plan.json")
```

Render with Blender installed:

```bash
blender --background --factory-startup --python production/blender_factory.py -- data/scene-plan.json artifacts/phase3
```

**Important limitations:** the current assets are still procedural block-style prototypes, not finished production-grade character models. The new captions and gestures are basic; lip-sync, detailed facial acting, a larger location-specific asset library, advanced character rigs and polished art direction remain future improvements. The CI smoke render is for pipeline verification, not final YouTube-quality output. The production plan uses vertical 1080×1920 output at 24 FPS.

## Security, copyright and cost

- No credentials or paid services are required for Phases 1–3.
- YouTube publishing remains disabled by default.
- Research references are used to identify patterns, not to reproduce another creator's complete scripts or videos.
- Use only original or appropriately licensed assets and audio.
- Never commit OAuth tokens, API keys, passwords, or private model files.
- GitHub Actions is for lightweight tests and demonstrations, not unlimited GPU rendering.
- No paid service is activated by this repository.

## Development rules

Implement one bounded feature at a time, add tests, run them, update documentation, and report exact results. Do not mark later-phase integrations as complete or introduce placeholders that imply otherwise.
