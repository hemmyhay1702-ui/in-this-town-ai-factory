# In This Town AI Factory

An offline-capable, cloud-executed foundation for original Roblox-inspired animated storytelling Shorts. Development follows the master technical blueprint in tested phases.

## Phase 1 — Repository and cloud foundation

Completed: Python configuration, structured logging, SQLite persistence, basic orchestration and job tracking, automated tests, and a GitHub Actions smoke workflow. GitHub-hosted runners are ephemeral; workflow artifacts are retained for 30 days and are not permanent database hosting.

## Phase 2 — Story intelligence

The current Phase 2 baseline includes:

- **Research storage:** SQLite records for video references, publication details, available metrics, themes, hook patterns and notes. Research is entered explicitly; the system does not invent references or metrics.
- **Trend analysis:** ranks themes by frequency and the presence of recorded view evidence. It labels its score as a sample-based priority indicator, not a prediction.
- **Structured story generation:** creates a story package with title, hook, summary, recurring character descriptions, five scene beats, dialogue, emotional direction, sound-effect guidance, estimated duration and captions.
- **Originality check:** compares a new title/summary with stored stories using token-set similarity.
- **Continuity check:** validates unique character names, sequential scene numbering, known scene characters, locations and dialogue.
- **Persistence:** saves generated scripts and scene breakdowns to SQLite.

**Important limitation:** local_rule_based_v1 is a deterministic offline baseline, not a language-model-powered creative agent. It proves the data contracts and pipeline. A locally hosted model can be evaluated and integrated in a later, separately tested improvement. Trend scores are based only on the research records supplied to the database.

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

The command analyses the research already stored in the selected database, generates a story, runs continuity checks, and saves the story and scene breakdown. With no research records, trend output is empty rather than fabricated.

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
- config/: application and production settings.
- tests/: automated tests using temporary SQLite databases.
- .github/workflows/: Phase 1 foundation and Phase 2 story-intelligence workflows.

## GitHub Actions

The Phase 1 workflow tests the foundation and uploads its SQLite database as an artifact. The Phase 2 workflow runs all tests, generates a sample story on GitHub-hosted infrastructure, and uploads phase2-demo.sqlite3 as the phase-2-story-intelligence-demo artifact (30-day retention).



## Phase 3 — Visual production

Phase 3 adds a first automated Blender scene-production path:

- **Director agent:** converts a Phase 2 story into a machine-readable scene plan with frame ranges, locations, character positions, camera presets, dialogue and captions.
- **Reusable characters:** creates consistent block-proportioned characters from reusable primitive-based rigs and persistent colour palettes.
- **Reusable town set:** builds a reusable street, buildings, road markings and trees.
- **Animation and camera:** keyframes character positioning and camera movement for each story scene.
- **Headless rendering:** runs Blender in background mode and saves a .blend project, MP4 render and JSON manifest.

Run the director locally:

```bash
python - <<'PY'
import json
from agents.director_agent import create_visual_plan

with open("story.json", encoding="utf-8") as handle:
    story = json.load(handle)["story"]["script"]
create_visual_plan(story, "data/scene-plan.json")
PY
```

Render with Blender installed:

```bash
blender --background --factory-startup --python production/blender_factory.py -- data/scene-plan.json artifacts/phase3
```

The Phase 3 GitHub Actions workflow installs Blender, runs the full Python test suite, creates a sample story, builds a shortened test scene plan, renders an animated sequence, verifies the Blender project and MP4, and uploads the output as `phase-3-visual-production-demo`.

**Important limitations:** the current assets are procedurally generated block-style prototypes, not finished production-grade character models. Character facial animation, lip-sync, detailed gestures, a full town asset library and polished art direction remain future improvements. The GitHub Actions smoke render is intentionally low-resolution and short to keep CI practical; it is not a final YouTube-quality render. The local Blender command uses the complete scene durations and the plan's configured vertical output dimensions.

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
