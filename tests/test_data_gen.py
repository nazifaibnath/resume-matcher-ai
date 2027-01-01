import json
import os
import subprocess
import sys

from matcher.data_gen import generate

FILES = ["candidates.jsonl", "jobs.jsonl", "applications.jsonl"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def run_in_new_process(out_dir, hash_seed):
    """Run the generator as a fresh program, like a teammate would."""
    env = {**os.environ, "PYTHONHASHSEED": hash_seed}
    subprocess.run(
        [sys.executable, "-m", "matcher.data_gen", "--out", str(out_dir), "--seed", "42"],
        check=True,
        env=env,
    )


def test_two_runs_are_byte_identical(tmp_path):
    run_in_new_process(tmp_path / "a", "1")
    run_in_new_process(tmp_path / "b", "2")
    for name in FILES:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_different_seed_gives_different_data(tmp_path):
    generate(tmp_path / "a", seed=42)
    generate(tmp_path / "b", seed=7)
    assert (tmp_path / "a" / FILES[0]).read_bytes() != (tmp_path / "b" / FILES[0]).read_bytes()


def test_counts_and_fields(tmp_path):
    generate(tmp_path)
    candidates, jobs, apps = (load(tmp_path / name) for name in FILES)
    assert (len(candidates), len(jobs), len(apps)) == (300, 60, 1200)
    assert set(candidates[0]) == {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"}
    assert set(jobs[0]) == {"job_id", "title", "required_skills", "preferred_skills", "created_at"}
    assert set(apps[0]) == {"candidate_id", "job_id", "applied_at", "shortlisted"}


def test_applications_are_valid(tmp_path):
    generate(tmp_path)
    candidates, jobs, apps = (load(tmp_path / name) for name in FILES)
    candidate_ids = {c["candidate_id"] for c in candidates}
    created = {j["job_id"]: j["created_at"] for j in jobs}
    for a in apps:
        assert a["candidate_id"] in candidate_ids
        assert a["shortlisted"] in (0, 1)
        assert created[a["job_id"]] <= a["applied_at"] <= "2026-12-31T23:59:59"
    assert len({(a["candidate_id"], a["job_id"]) for a in apps}) == len(apps)
    months = {a["applied_at"][:7] for a in apps}
    assert months == {f"2026-{m:02d}" for m in range(7, 13)}


def test_data_is_messy(tmp_path):
    generate(tmp_path)
    candidates = load(tmp_path / "candidates.jsonl")
    skills = {s for c in candidates for s in c["raw_skills"]}
    assert {"Python", "python ", "Node.js", "NodeJS"} <= skills
    assert any(c["years_exp"] == 0 and len(c["raw_skills"]) <= 1 for c in candidates)
    