# Implementation plan: Release 1

Frozen on 2026-11-29: 14 calendar days × 2 focused hours, 28 hours in total. Scope, rules and cut order are in [ADR-0001](decisions/0001-release-1-scope.md); every decision is in the [decision log](decisions/README.md).

## Daily structure

| Time | Activity |
|---|---|
| 15 min | Review yesterday's result and today's objective |
| 75 min | Implement the day's primary task |
| 30 min | Test, document, commit; record blockers in the commit message |

A day is done only when its tests pass and the work is committed. If a day overruns, apply the cut order in ADR-0001. Security controls and evidence verification are never deferred.

## Schedule

| Day | Date | Focus | Build | Done when |
|---|---|---|---|---|
| 1 | 29 Nov | Environment and architecture | Repo, hashed lock, Compose profiles with guard, app image, CI, decision log, this plan | `scripts/check.py --audit` passes; Compose policy tests pass; `stack.py up core --build` brings Postgres and the API up healthy |
| 2 | 30 Nov | PostgreSQL and data model | Roles and ownership (ADR-0003); databases `platform`, `source_app`, `warehouse`; seeded synthetic orders; warehouse tables; Alembic baseline with core tables and RLS; lineage config loader | Migrations apply to an empty DB; runtime roles can't alter objects; collector roles can't write source or warehouse; tenant B reads zero tenant-A rows |
| 3 | 1 Dec | Airflow integration | `pipelines` profile (Airflow 3.3.2, LocalExecutor, own metadata DB); logins `viewer`, `user`, `admin`; DAG `load_orders`, tagged `demo`, with SQL in files; fault injector (rename, retype, restore); recorded API fixtures | DAG succeeds; injected rename fails `extract_orders` with a column error in its log; restore then succeeds; running every task twice leaves identical warehouse state |
| 4 | 2 Dec | Incident detection | Schema snapshots with canonical fingerprints; drift classification against declared consumer columns; Airflow run collector; incidents with fingerprint dedupe and correlation | **Milestone 1:** a fault opens exactly one incident; 20 healthy cycles open none; a benign added column opens none; re-collecting unchanged state writes nothing |
| 5 | 3 Dec | Evidence collection | Evidence items with source references and hashes; redaction before insert; log window, schema diff, run states, impact, DAG-folder snapshot and Airflow DAG-version facts; insert/select-only grants and trigger; freeze evaluation spec | Runtime roles can't update or delete evidence; a planted secret is never stored; Airflow down gives an `unavailable` item; spec hash recorded in ADR-0012 |
| 6 | 4 Dec | Agent foundation | LangGraph graph with all nodes on the fake LLM; per-tenant checkpoint schemas and roles (ADR-0005); server-generated thread IDs; budget accounting | Graph completes on the fake; killed between nodes, it resumes without duplicate evidence; checkpoint tests 1–3 pass |
| 7 | 5 Dec | LLM integration | Gemini provider (structured output; tool calls in separate requests); retries, alternate model, rules-only fallback; LLM call records; `scripts/check_models.py`; replay fixtures from synthetic runs | Live model check passes and is recorded in ADR-0011; malformed output gets one repair, then `needs_human`; provider down gives `analysis_degraded`; replay tests run with no key |
| 8 | 6 Dec | Evidence verification | Verifier: citations exist, quotes are verbatim, category rules, status assignment, unit-meaning flag; rules-only baseline | **Milestone 2:** a live investigation of the demo incident yields the schema break `confirmed` by rule, linked to evidence; a fabricated ID, a misquote or a non-supporting citation is never confirmed |
| 9 | 7 Dec | RBAC and authorization | `scripts/devtoken.py` and JWKS verification; principal lookup per request; permission checks from the RBAC matrix; tenant set from the principal | Matrix tests pass; nine token rejections pass; cross-tenant API reads return 404; checkpoint tests 4–5 pass |
| 10 | 8 Dec | Human approval | Action catalog (`rerun_airflow_tasks`, `propose_patch`); allowlist in git; request snapshot by the collector (ADR-0008); approval by a different person, 24 hours, single use, bound to the snapshot hash; DAG-folder diff for the approver | A change in each snapshot group invalidates; self, expired, reused and deactivated-approver approvals are rejected; non-allowlisted and non-demo targets are rejected |
| 11 | 9 Dec | Controlled execution | Executor: kill switch, demo target, re-snapshot with dry run, intent with idempotency key, single clear, verification, reconciler; contract tests C1–C3 (ADR-0009) | **Milestone 3:** nothing executes without a valid, matching approval; killed at four points, the executor causes at most one clear (fake); C1–C3 pass on 3.3.2 |
| 12 | 10 Dec | Audit and guardrails | Hash-chained audit log; `scripts/verify_integrity.py` with head export; hostile-model injection tests via task logs, column comments and SQL comments; secret scanning in CI | Runtime roles can't alter audit rows; a superuser edit is detected; a rewrite after a head export is detected; zero unauthorized state changes in injection tests |
| 13 | 11 Dec | Evaluation and testing | End-to-end test; failure scenarios (LLM down, Airflow down, executor crash after the call, precondition change after approval); held-out generation from the frozen spec; baselines; report; C4–C6; 3.4.0 run (45-minute timebox); performance baseline | Report gives counts with Wilson intervals against the targets; end-to-end test passes; results appended to ADR-0009 and ADR-0012 |
| 14 | 12 Dec | Demonstration and documentation | README quickstart, architecture diagram, demo walkthrough script, limitations, final report | **Milestone 4:** the demo reproduces from the README on this laptop |

## Milestones

1. **Day 4, detection works.** A pipeline fails because of schema drift, and the system detects it deterministically.
2. **Day 8, AI investigation works.** The agent explains the incident from verifiable evidence, and code, not the model, assigns status.
3. **Day 11, safe remediation works.** Nothing executes without a valid, bound, unexpired human approval.
4. **Day 14, complete demonstration.** You can reproduce an incident, investigate it, approve a remediation, execute it, and inspect its audit record.

## Release acceptance (Day 14)

1. From a clean clone, one documented command starts the stack, and one script injects the schema change.
2. The fault opens exactly one incident; 20 healthy cycles open none.
3. The schema break is `confirmed` by rule, the unit meaning of `amount_cents` shows as unverified, and downstream impact is listed.
4. After the proposed patch is applied, a rerun needs an operator request and a different approver. It runs once and reaches `verified`.
5. Each of the following is rejected:
   - Viewer approval.
   - A self, expired, altered or reused approval.
   - A deactivated approver.
   - Any changed precondition: code, DAG version or structure, schema, task instances, payload, allowlist, state store.
   - A non-allowlisted task.
   - A non-demo target.
   - A cross-tenant read.
6. Killing the executor at any of four points produces at most one effective clear (fake Airflow). The after-call case also passes live, unless cut under ADR-0001.
7. Hostile-model tests across task logs, column comments and SQL comments cause zero unauthorized state changes.
8. With the LLM unavailable, the incident still has its evidence and a rule-based summary.
9. Runtime roles can't update or delete evidence or audit rows, and a superuser edit is detected.
10. Airflow contract tests C1–C3 pass on 3.3.2.
11. CI passes with no LLM key and a clean dependency audit.
12. The held-out report gives every metric as counts with intervals against the committed targets, alongside both baselines.

## Schedule risks

- **Days 3, 11 and 13 are the likeliest to overrun:** Airflow on Docker Desktop, the executor with live contract tests, and evaluation with the 3.4.0 run. There's no buffer day; the cut order is the buffer.
- **Free-tier quotas are unpublished.** The Day 7 check shows yours. Evaluation runs are capped and resumable.
- **Airflow and Docker memory.** Airflow needs Docker Desktop with enough memory. Cap the WSL2 VM, and never run `pipelines` with `llm-local`.
