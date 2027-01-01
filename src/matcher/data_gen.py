"""Seeded synthetic data: candidates, jobs and application outcomes.

Run with:  python -m matcher.data_gen
"""
import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
N_CANDIDATES = 300
N_JOBS = 60
N_APPLICATIONS = 1200

# Fixed dates. Never use datetime.now(): it changes on every run.
WINDOW_START = datetime(2026, 7, 1)
WINDOW_END = datetime(2026, 12, 31, 23, 59, 59)

CITIES = ["Dhaka", "Chattogram", "Sylhet", "Khulna", "Rajshahi", "Remote"]

# Canonical skill name -> the messy ways people actually type it.
SKILLS = {
    "python": ["Python", "python ", "PYTHON", "Python3"],
    "javascript": ["JavaScript", "javascript", "JS"],
    "nodejs": ["Node.js", "NodeJS", "node js"],
    "react": ["React", "ReactJS", "React.js"],
    "sql": ["SQL", "sql", " Sql"],
    "postgresql": ["PostgreSQL", "Postgres", "postgres "],
    "docker": ["Docker", "docker"],
    "aws": ["AWS", "Amazon Web Services", "aws"],
    "machine learning": ["Machine Learning", "ML", "machine-learning"],
    "fastapi": ["FastAPI", "Fast API", "fastapi"],
    "git": ["Git", "git ", "GIT"],
    "excel": ["Excel", "MS Excel"],
}

ROLES = {
    "Backend Engineer": ["python", "sql", "fastapi", "docker", "postgresql", "git", "aws"],
    "Frontend Engineer": ["javascript", "react", "nodejs", "git", "docker"],
    "Data Analyst": ["sql", "excel", "python", "postgresql", "machine learning"],
    "ML Engineer": ["python", "machine learning", "docker", "aws", "sql", "git"],
    "Full Stack Developer": ["javascript", "react", "nodejs", "sql", "postgresql", "git"],
}

def messy(rng, skill):
    """Return one random spelling of a canonical skill."""
    return rng.choice(SKILLS[skill])


def random_time(rng, start, end):
    """Return a random moment between start and end (inclusive)."""
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, seconds))

def make_candidates(rng):
    """Return (public records, hidden true skills per candidate)."""
    candidates, truth = [], {}
    for i in range(1, N_CANDIDATES + 1):
        cid = f"C{i:04d}"
        role = rng.choice(list(ROLES))
        fresh_grad = rng.random() < 0.25
        years = 0 if fresh_grad else rng.randint(1, 12)
        pool = ROLES[role]

        if fresh_grad:
            skills = rng.sample(pool, rng.randint(0, 2))  # sparse profile
        else:
            skills = rng.sample(pool, rng.randint(2, len(pool)))
            extra = rng.choice(list(SKILLS))
            if extra not in skills:
                skills.append(extra)

        raw_skills = [messy(rng, s) for s in skills]
        if raw_skills and rng.random() < 0.1:
            raw_skills.append(raw_skills[0].lower())  # accidental duplicate

        city = rng.choice(CITIES)
        listed = ", ".join(s.strip() for s in raw_skills) or "still learning"
        if fresh_grad:
            text = f"Fresh graduate from {city} seeking a {role} role. Skills: {listed}."
        else:
            text = f"{role} in {city} with {years} years of experience. Skills: {listed}."

        candidates.append({
            "candidate_id": cid,
            "city": city,
            "years_exp": years,
            "raw_skills": raw_skills,
            "resume_text": text,
        })
        truth[cid] = skills
    return candidates, truth

def make_jobs(rng):
    """Return (public records, hidden true skills and dates per job)."""
    jobs, truth = [], {}
    for i in range(1, N_JOBS + 1):
        jid = f"J{i:03d}"
        title = rng.choice(list(ROLES))
        picked = rng.sample(ROLES[title], 5)
        required, preferred = picked[:3], picked[3:]
        # Jobs open in the first five months so people have time to apply.
        created = random_time(rng, WINDOW_START, datetime(2026, 11, 30))
        jobs.append({
            "job_id": jid,
            "title": title,
            "required_skills": [messy(rng, s) for s in required],
            "preferred_skills": [messy(rng, s) for s in preferred],
            "created_at": created.isoformat(),
        })
        truth[jid] = {"required": required, "preferred": preferred, "created": created}
    return jobs, truth

def make_applications(rng, cand_truth, job_truth):
    """Pick unique (candidate, job) pairs and decide who gets shortlisted."""
    pairs = [(c, j) for c in cand_truth for j in job_truth]
    rows = []
    for cid, jid in rng.sample(pairs, N_APPLICATIONS):
        have = cand_truth[cid]
        job = job_truth[jid]
        req = sum(s in have for s in job["required"]) / len(job["required"])
        pref = sum(s in have for s in job["preferred"]) / len(job["preferred"])
        # Better match -> higher chance, but never certain (real life is noisy).
        chance = 0.05 + 0.60 * req + 0.20 * pref
        rows.append({
            "candidate_id": cid,
            "job_id": jid,
            "applied_at": random_time(rng, job["created"], WINDOW_END).isoformat(),
            "shortlisted": 1 if rng.random() < chance else 0,
        })
    rows.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))
    return rows

def write_jsonl(path, rows):
    """Write one JSON object per line, with the same bytes on every OS."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")


def generate(out_dir, seed=SEED):
    """Create all three files inside out_dir."""
    rng = random.Random(seed)  # our own private random generator
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    candidates, cand_truth = make_candidates(rng)
    jobs, job_truth = make_jobs(rng)
    applications = make_applications(rng, cand_truth, job_truth)

    write_jsonl(out / "candidates.jsonl", candidates)
    write_jsonl(out / "jobs.jsonl", jobs)
    write_jsonl(out / "applications.jsonl", applications)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic data.")
    parser.add_argument("--out", default="data/synthetic")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    generate(args.out, args.seed)
    print(f"Wrote candidates, jobs and applications to {args.out}")


if __name__ == "__main__":
    main()
    