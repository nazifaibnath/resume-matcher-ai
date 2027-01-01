# resume-matcher-ai

Synthetic, reproducible data for a resume-to-job matcher. Runs on a laptop CPU. No API keys.

Requires Python 3.12 or newer.

## 1. Set up

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Generate data

```bash
python -m matcher.data_gen
```

Writes `candidates.jsonl` (300), `jobs.jsonl` (60) and `applications.jsonl` (1,200) to `data/synthetic/`.

## 3. Test

```bash
pytest
```