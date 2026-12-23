# In This Town AI Factory

An offline-capable, cloud-executed production foundation for original Roblox-inspired animated storytelling Shorts. Development follows the supplied master technical blueprint and proceeds in tested phases.

## Phase 1 status

Phase 1 provides the repository and cloud foundation: Python configuration, structured logging, SQLite persistence, a basic orchestrator and job tracker, automated tests, and a GitHub Actions smoke workflow. Later production agents are not represented as completed.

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
python -m orchestrator.manager --config config/settings.yaml
python -m pytest -q
```

The smoke command creates a foundation job and advances it through the available lifecycle to `APPROVED`. The job is persisted in SQLite.

## Configuration

- `config/settings.yaml`: application, database, logging, and orchestrator settings.
- `config/production.yaml`: future video defaults; no renderer is activated in Phase 1.
- `config/models.yaml`: future local model registry.
- `config/publishing.yaml`: publishing is disabled by default.
- `.env.example`: documented environment-variable overrides (copy to `.env` for local use; do not commit secrets).

Relative database paths are resolved from the repository root. Supported overrides are `ITT_ENV`, `ITT_DATABASE_PATH`, and `ITT_LOG_LEVEL`.

## Architecture

- `orchestrator/`: orchestration entry point and persistent job state transitions.
- `database/`: SQLite schema, connection setup, and job data model.
- `config/`: YAML configuration.
- `tests/`: automated tests using temporary SQLite databases.
- `.github/workflows/`: GitHub-hosted test and smoke workflow.

Jobs have unique UUIDs, JSON payload/result fields, timestamps, retry counts, and explicit states. Invalid state transitions are rejected. SQLite uses WAL mode, foreign keys, and a busy timeout.

## GitHub Actions persistence acceptance check

The `phase-1-foundation.yml` workflow runs on GitHub-hosted infrastructure, installs dependencies, runs tests, executes the orchestrator, and uploads its SQLite database as a workflow artifact. This demonstrates execution independent of the owner's PC and allows the generated result to be retrieved from the workflow run's **Artifacts** section.

GitHub-hosted runners are ephemeral. The artifact is retained for 30 days by the workflow; this is not a claim of permanent database hosting. A persistent cloud worker and durable object storage remain later infrastructure decisions.

## Security and cost

- No credentials or paid services are required for Phase 1.
- YouTube publishing is disabled by default.
- Never commit OAuth tokens, API keys, passwords, or private model files.
- GitHub Actions is used for lightweight CI and smoke jobs, not unlimited GPU rendering.
- No paid service is activated by this repository.

## Development rules

Implement one bounded feature at a time, add tests, run them, update documentation, and report exact results. Do not mark later-phase integrations as complete or introduce placeholders that imply otherwise.
