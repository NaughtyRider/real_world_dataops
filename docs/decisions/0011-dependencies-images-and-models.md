# ADR-0011: Dependencies, images and model availability

- Status: Accepted, 2026-11-29
- Implements: correction 5

## Decision

### Python dependencies

- Python 3.12. `pyproject.toml` pins every direct dependency exactly.
- `uv lock` resolves the full tree with a 14-day cool-off: `exclude-newer` is 2026-11-15, so nothing released in the two weeks before locking is used.
- `uv export` writes two hashed requirement files:
  - `requirements/app.txt` for the runtime.
  - `requirements/dev.txt` for the runtime plus tools.
- Installs use `pip install --require-hashes --only-binary=:all:`. Every file is hash-checked and nothing is built from source.
- There's no installable package. Code runs from `src/` on `PYTHONPATH`, which removes the build step and its unhashed build dependencies.
- mypy replaces pyright. pyright's PyPI wheel bundles Node.js, and it failed to install on Windows during verification because a path was too long.

### Container images

Each image is pinned by digest. Each was checked against Docker Hub: the tag resolves to the digest, and fetching the manifest by digest succeeds.

| Image | Index digest | Use |
|---|---|---|
| `postgres:18.7` | `sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328` | Platform, source and warehouse databases; Airflow metadata |
| `python:3.12-slim` | `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` | Platform services |
| `apache/airflow:3.3.2-python3.12` | `sha256:9df9c8be4096b9cc626bd7cb1f2b8c712eef66c59c615f8c7e6200871ca10bd1` | Pipelines (pinned) |
| `apache/airflow:3.4.0-python3.12` | `sha256:818f94affc5bd7ce0be0cc04f2ace09aa8382e65190a73a08881229ff32700cb` | Contract comparison only |

Postgres 18 images keep data in `/var/lib/postgresql/18/docker` and declare the volume at `/var/lib/postgresql`. That's where the data volume mounts, not the pre-18 `/var/lib/postgresql/data`.

GitHub Actions are pinned to commits:
- `actions/checkout` v7.0.1: `3d3c42e5aac5ba805825da76410c181273ba90b1`.
- `actions/setup-python` v7.1.0: `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`.

### Models

The models are chosen in ADR-0006. Their availability is checked three ways:
1. **Documentation**, checked 2026-11-29. Both models are listed with a free tier, function calling and structured outputs, and India is an available region.
2. **Live**, on Day 7. `scripts/check_models.py` is run manually with your key and makes one structured-output request and one tool-calling request per model.
3. **Every evaluation report** records the model IDs it ran with.

If a model is withdrawn, the alternate takes over and the held-out set is re-run.

### Re-pinning

Re-pin on a security advisory, or before R2. Re-pinning repeats the verification below.

## Verification

Verified 2026-11-29, before committing the lock:
- `uv lock` resolved 99 packages. The newest file in the lock was uploaded on 2026-11-14.
- `requirements/app.txt` pins 65 packages and `requirements/dev.txt` pins 98, each with hashes.
- A fresh Windows venv installed `requirements/dev.txt` with `--require-hashes --only-binary=:all:`, and `pip check` found no conflicts.
- `requirements/app.txt` installed for `x86_64-manylinux_2_28` with hash checking and no source builds: 63 packages, the other two being Windows-only.
- `pip-audit` found no known vulnerabilities in `requirements/dev.txt`, which is a superset of the runtime lock.
- All four image digests and both Action commits were resolved from their registries.
- `scripts/check.py`: ruff, mypy and 45 tests passed. The tests include Compose policy, digest and hash pinning, and git-ignore checks.

Verified 2026-12-01, with Docker Desktop running (8 GB VM, 12 CPUs):
- `scripts/stack.py up core --build` built `dataops-app:dev` from `requirements/app.txt` with `--require-hashes --only-binary=:all:` and brought Postgres and the API up healthy in 56 seconds, including image pulls.
- The image holds 63 packages, matching the Linux install count above. It's 274 MB.
- `GET /healthz` from the host returned 200.
- Postgres reports 18.7, with its data directory at `/var/lib/postgresql/18/docker`.
- The API container runs as uid 10001 with a read-only root filesystem, all capabilities dropped and `no-new-privileges`. Both ports bind to 127.0.0.1 only.
- At idle, Postgres used 36 MiB and the API 40 MiB.

To verify:
- Day 7: the live model check.

Note: this laptop's Docker Desktop (Engine 27.1.1, Compose 2.29.1) is from 2024. It supports everything R1 uses; updating it is outside R1.
