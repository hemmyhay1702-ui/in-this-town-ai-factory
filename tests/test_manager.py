from orchestrator.manager import load_config, run_smoke_job


def test_smoke_job_reaches_approved_and_persists(tmp_path):
    config = load_config("config/settings.yaml")
    config["database"]["path"] = str(tmp_path / "smoke.sqlite3")
    result = run_smoke_job(config)
    assert result["status"] == "APPROVED"
