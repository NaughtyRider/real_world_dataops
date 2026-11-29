# Decision log

The architecture was frozen on 2026-11-29 (Day 1), and implementation follows these records. To change a decision, add a new ADR that supersedes the old one; don't edit an accepted decision in place.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-release-1-scope.md) | Release 1 scope, 28-hour schedule, budget, cut order | Accepted |
| [0002](0002-architecture-and-trust-boundaries.md) | Modular monolith, four processes, LLM as untrusted reasoning | Accepted |
| [0003](0003-data-stores-roles-and-ownership.md) | One Postgres instance, migration owner separate from runtime roles, declared lineage | Accepted |
| [0004](0004-tenancy.md) | Single-tenant deployment with tested tenant boundaries | Accepted |
| [0005](0005-checkpoint-isolation.md) | Schema-per-tenant LangGraph checkpoints, server-side thread IDs | Accepted |
| [0006](0006-investigation-and-llm.md) | Investigation graph, Gemini models, budgets, fallbacks | Accepted |
| [0007](0007-identity-and-authorization.md) | Development test tokens, RBAC matrix, layered enforcement | Accepted |
| [0008](0008-remediation-safety-and-approval-binding.md) | Demo-only reruns; approval bound to action, data and DAG code | Accepted |
| [0009](0009-airflow-version-and-clear-contract.md) | Airflow 3.3.2 pinned, bounded 3.4.0 comparison, clear contract tests | Accepted |
| [0010](0010-evidence-and-audit-integrity.md) | Application-enforced immutability with tamper-evident integrity verification | Accepted |
| [0011](0011-dependencies-images-and-models.md) | Hashed lock, digest-pinned images, model availability checks | Accepted |
| [0012](0012-evaluation-methodology.md) | Held-out evaluation with intervals and baselines, scaled to 28 hours | Accepted |
| [0013](0013-retrieval-deferred.md) | Retrieval deferred; hybrid search and reranking design with an adoption gate | Accepted as deferred work |

## Final corrections (2026-11-29)

| Correction | Where |
|---|---|
| 1. LangGraph checkpoint isolation | ADR-0005, ADR-0004 |
| 2. Approval bound to DAG code | ADR-0008 |
| 3. Bounded Airflow 3.4.0 comparison | ADR-0009 |
| 4. Evidence immutability wording and ownership | ADR-0010, ADR-0003 |
| 5. Dependency, image, API and model verification | ADR-0011, ADR-0009 |

## Changes from plan v2

- R1 is now the 28-hour, one-scenario release (ADR-0001). Scenario 2 and the console move to later releases.
- dbt is removed from R1; lineage is declared in config (ADR-0003).
- OpenTelemetry, Jaeger, Hypothesis and Schemathesis are removed from R1.
- pyright is replaced by mypy, because pyright's wheel failed to install on Windows (ADR-0011).
- The `devauth` container is replaced by a command-line token minter (ADR-0007).
- The approval snapshot now binds DAG code and checks the task graph (ADR-0008).
- The runbook-retrieval experiment moves to ADR-0013.

Each ADR ends with how its decision is verified. "Verified" gives the date it was checked. "To verify" names the day and the test that will check it.
