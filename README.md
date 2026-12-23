# In This Town AI Factory

An offline-capable, cloud-executed production foundation for original Roblox-inspired animated storytelling Shorts. The project is being built incrementally; this repository currently contains the Phase 1 foundation only.

## Project status

- **Current phase:** Phase 1 — Repository and cloud foundation
- **Implemented:** Python package layout, YAML configuration, structured logging, SQLite persistence, basic orchestration, automated tests, and a GitHub Actions smoke workflow.
- **Not yet implemented:** Story intelligence, Blender production, audio/video generation, quality assurance, YouTube publishing, and dashboard. These belong to later phases.

## Requirements

- Python 3.11 or newer
- Git for local development
- GitHub Actions for hosted CI

The core job tracker uses SQLite and the Python standard library. PyYAML is used to load configuration; pytest is used for tests.

## Quick start

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m orchestrator.manager --config config/settings.yaml
pytest
```

The default command creates or resumes a small foundation smoke job in the configured SQLite database and prints its final state. The database directory is created automatically.

## Configuration

- `config/settings.yaml`: application name, environment, database path, logging, and orchestrator defaults.
- `config/production.yaml`: future production defaults (no production engine is activated in Phase 1).
- `config/models.yaml`: future local model registry.
- `config/publishing.yaml`: safe publishing defaults; publishing is disabled.

Paths are resolved relative to the repository root unless absolute. Environment variables can override selected settings; see `.env.example`. Do not commit real credentials or model files.

## Architecture

- `orchestrator/`: job lifecycle coordination and state transitions.
- `database/`: SQLite connection setup, schema initialization, and job persistence.
- `config/`: human-editable YAML configuration.
- `tests/`: unit and integration-style tests using temporary databases.
- `.github/workflows/`: hosted test and persistence smoke workflow.

The job tracker uses explicit states and validates transitions. Every job has a unique ID, timestamps, a JSON payload, and an error field. SQLite uses WAL mode, foreign keys, and a busy timeout. The database is suitable for initial development; a later PostgreSQL migration should preserve the repository/service boundary.

## GitHub Actions persistence check

The `phase-1-foundation.yml` workflow runs on GitHub-hosted infrastructure, installs dependencies, runs tests, creates a SQLite database through the orchestrator, and uploads the resulting database as a workflow artifact. This demonstrates that the job can run while the owner's PC is off and that its result can be retrieved later from the workflow run's **Artifacts** section.

GitHub-hosted runners are ephemeral. The artifact is the retrieval mechanism for this acceptance test, not a claim of permanent database hosting. Persistent cloud-worker/object storage is a later infrastructure decision.

## Security and cost

- No credentials are required for Phase 1.
- YouTube publishing is disabled by default.
- Never commit OAuth tokens, API keys, passwords, or private model files.
- GitHub Actions is used for lightweight CI/smoke jobs, not unlimited GPU rendering.
- No paid service is activated by this repository.

## Development workflow

For each phase: inspect existing code, implement one bounded feature, add and run tests, update documentation, and report exact results. Do not mark unimplemented integrations as complete. See the supplied master technical blueprint for the full product requirements and acceptance criteria.
