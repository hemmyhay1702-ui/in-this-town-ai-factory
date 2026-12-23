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

## Security, copyright and cost

- No credentials or paid services are required for Phases 1–2.
- YouTube publishing remains disabled by default.
- Research references are used to identify patterns, not to reproduce another creator's complete scripts or videos.
- Use only original or appropriately licensed assets and audio.
- Never commit OAuth tokens, API keys, passwords, or private model files.
- GitHub Actions is for lightweight tests and demonstrations, not unlimited GPU rendering.
- No paid service is activated by this repository.

## Development rules

Implement one bounded feature at a time, add tests, run them, update documentation, and report exact results. Do not mark later-phase integrations as complete or introduce placeholders that imply otherwise.
