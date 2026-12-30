# Agent instructions: cts-code-metrics

This repository collects code metrics with `cloc` and Git history, then publishes a static dashboard from `docs/` on GitHub Pages.

## Setup

Python 3.13 is required. Use the shared installer:

```bash
bash scripts/setup.sh
```

That script installs system tools (`git`, `gh`, `cloc` when missing), installs `uv` if needed, installs Python 3.13, and runs `uv sync --locked`. Failures must stop the setup; do not hide install errors.

The same script is used by:

- `.devcontainer/devcontainer.json`
- `.cursor/environment.json`
- `.github/workflows/ci.yml`

## Build, test, and lint

```bash
uv sync --locked
uv run ruff check .
uv run pytest
```

CI runs those commands on pull requests.

## Preview

Serve the dashboard locally on port 8080:

```bash
uv run python -m http.server 8080 --directory docs
```

Then open `http://localhost:8080/`.

## Collect metrics locally

The collector needs `git`, `gh`, and `cloc` on `PATH`, plus GitHub CLI authentication:

```bash
gh auth login
uv run python -u scripts/collect_metrics.py \
  --repo-list config/repos.txt \
  --workspace .cache/repos \
  --output data \
  --since 2026-01-01
```

Copy `data/*.csv` to `docs/data/` after a successful local run if you need to refresh the dashboard files.

## Secrets

- Copy `.env.example` to `.env` for local names only. Never commit `.env` or real tokens.
- `GH_TOKEN` is optional locally when `gh` is already authenticated.
- `METRICS_REPO_TOKEN` lives in GitHub Actions secrets for the scheduled metrics workflow.
- Do not put tokens, PATs, or `.env` contents in the repository, issues, or pull requests.

## What not to touch

- Do not change GitHub Pages hosting, DNS, billing, or branch protection.
- Leave the scheduled publish workflow in `.github/workflows/collect-metrics.yml` alone unless the owner asks. That job still commits metrics and pushes to `main`.
- Do not commit clone caches (`.cache/`, `repos/`), virtualenvs, or generated local output.
- Do not push directly to `main`. Open a pull request.

## Validation

- Python: `uv sync --locked`, `uv run ruff check .`, `uv run pytest`
- After dashboard edits, preview `docs/` on port 8080 and confirm the CSV files in `docs/data/` still load.
