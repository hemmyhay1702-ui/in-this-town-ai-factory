from orchestrator.job_tracker import JobTracker
from database.database import initialize_database


def tracker(tmp_path):
    path = str(tmp_path / "test.sqlite3")
    initialize_database(path)
    return JobTracker(path)


def test_job_persists_and_can_be_retrieved(tmp_path):
    jobs = tracker(tmp_path)
    created = jobs.create_job("test", {"topic": "town"})
    fetched = jobs.get_job(created.id)
    assert fetched is not None
    assert fetched.status == "PENDING"
    assert fetched.payload == {"topic": "town"}


def test_valid_transition_and_result(tmp_path):
    jobs = tracker(tmp_path)
    job = jobs.create_job("test")
    updated = jobs.transition(job.id, "RESEARCHED")
    assert updated.status == "RESEARCHED"
    updated = jobs.transition(job.id, "SCRIPTED", result={"ok": True})
    assert updated.result == {"ok": True}


def test_invalid_transition_is_rejected(tmp_path):
    jobs = tracker(tmp_path)
    job = jobs.create_job("test")
    try:
        jobs.transition(job.id, "PUBLISHED")
    except ValueError as exc:
        assert "Invalid job transition" in str(exc)
    else:
        raise AssertionError("Invalid transition was accepted")


def test_failed_job_can_retry(tmp_path):
    jobs = tracker(tmp_path)
    job = jobs.create_job("test")
    jobs.transition(job.id, "FAILED", error_message="temporary failure")
    retried = jobs.transition(job.id, "RETRYING")
    assert retried.attempts == 1
    pending = jobs.transition(job.id, "PENDING")
    assert pending.status == "PENDING"
