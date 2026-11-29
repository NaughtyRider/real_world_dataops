# Real-World DataOps: Release 1

This demonstrates one data-pipeline incident handled end to end:
1. A source schema change breaks an Airflow pipeline.
2. The platform detects it deterministically.
3. An LLM investigates from stored evidence, and code verifies every claim.
4. A human approves a rerun.
5. A demo-only executor performs it and records a tamper-evident audit trail.

> **Status: Day 1 of 14.** The architecture was frozen on 2026-11-29. This isn't production software:
> - It refuses to run outside `dev` and `test`.
> - It uses synthetic data only.
> - It executes actions only against the local demo Airflow.

## Documents

- [Implementation plan](docs/plan.md): the 14 days × 2 hours schedule, with deliverables and acceptance criteria for each day.
- [Decision log](docs/decisions/README.md): ADR-0001 to ADR-0013.

## Requirements

- Windows 11 or Linux, Python 3.12, and Docker Desktop with Compose v2.
- On a 16 GB machine, cap Docker's WSL2 VM, for example with `memory=8GB` under `[wsl2]` in `%UserProfile%\.wslconfig`.

## Setup (PowerShell, from this folder)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --require-hashes --only-binary=:all: -r requirements/dev.txt
.venv\Scripts\python scripts/check.py --audit
```

`check.py` runs lint, format, type checks and unit tests. `--audit` adds a dependency vulnerability audit.

## Run the stack

```powershell
.venv\Scripts\python scripts/stack.py up core --build   # Postgres and the API; waits until healthy
curl.exe http://127.0.0.1:8000/healthz
.venv\Scripts\python scripts/stack.py down              # stops containers, keeps data
```

The first run creates `.env` with generated passwords; it's git-ignored. Every service binds to `127.0.0.1` only.

Compose profiles:

| Profile | Contents |
|---|---|
| `core` | Platform services |
| `pipelines` | Airflow, from Day 3 |
| `dev` | Development-only services |
| `llm-local` | A local LLM |

`stack.py` refuses to run `pipelines` and `llm-local` together.

## Updating dependencies

Edit the pins in `pyproject.toml`, then:

```powershell
.venv\Scripts\uv lock
.venv\Scripts\uv export --locked --no-dev --no-emit-project --format requirements-txt -o requirements/app.txt
.venv\Scripts\uv export --locked --all-groups --no-emit-project --format requirements-txt -o requirements/dev.txt
```

Before committing a new lock, repeat the verification in [ADR-0011](docs/decisions/0011-dependencies-images-and-models.md).
