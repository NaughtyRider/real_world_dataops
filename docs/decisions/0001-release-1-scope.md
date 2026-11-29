# ADR-0001: Release 1 scope, schedule and budget

- Status: Accepted, 2026-11-29
- Supersedes: plan v2 §2 and §11–14 (scope, 14-day slice, Release 1 milestones)

## Context

Plan v2 was approved in principle on 2026-11-29. The execution budget is fixed at 14 calendar days × 2 focused hours, 28 hours in total. Spend target is ₹0, with a ₹2,000 cap. That is enough for one credible, reproducible workflow. It is not enough for a production or multi-tenant platform.

## Decision

Release 1 (R1) delivers one incident workflow end to end, on synthetic data, deployed locally with Docker Compose:

schema drift detection → investigation → evidence verification → human approval → controlled remediation → audit

Must deliver:
- One working schema-drift incident scenario.
- Deterministic detection and evidence collection.
- LangGraph investigation with an LLM.
- Evidence-grounded responses and their evaluation.
- RBAC and human approval.
- Approval bound to the exact remediation action and DAG version (ADR-0008).
- A demo-only executor and an audit trail.
- An end-to-end reproducible demo.

Deferred beyond Day 14, not abandoned:
- Scenario 2 (missing or duplicate data) and Scenario 3 (cost).
- dbt. R1 lineage is declared in config (ADR-0003).
- The Streamlit console. The demo uses the API docs and a demo script.
- OpenTelemetry and Jaeger. R1 has structured logs and LLM call records.
- Property-based and API fuzz testing (Hypothesis, Schemathesis).
- Retrieval augmentation, including hybrid search and reranking (ADR-0013).
- Keycloak and enterprise SSO.
- Production-grade multi-tenancy.
- Multiple cooperating agents.
- Autonomous remediation.
- Kubernetes and cloud infrastructure.
- Cost optimisation and broad observability.

Rules:
1. No paid API dependency. Synthetic data only. Routine tests use fake or recorded LLM responses, and CI never holds an API key.
2. Airflow and a local LLM never run together. `scripts/stack.py` enforces this.
3. No feature expansion unless it fixes a blocker or a security flaw.
4. Every day ends with a tested, committed result.
5. Overruns cut optional polish, never security controls or evidence verification.
6. The code has no production mode. Settings accept only `dev` and `test`.

Cut order if the schedule slips:
1. The Airflow 3.4.0 comparison run (ADR-0009).
2. The live tests of Airflow's structural-change and DAG-versioning behaviour (C5, C6). The precondition that blocks structural changes stays.
3. The live executor crash test. Crash tests against the fake Airflow stay.
4. Evaluation set size. The methodology stays; the intervals widen.
5. Demo polish.

Never cut:
- The verifier.
- Approval binding.
- Executor preconditions.
- RBAC and tenant-boundary tests.
- Injection tests.
- Redaction.
- Evidence immutability.

Budget: ₹0 committed. Any spend needs explicit approval, including a paid model tier. The ₹2,000 cap is absolute.

## Consequences

R1 is a demonstration with published limitations, not production software. Breadth moves to later releases; the core architecture doesn't change.

## Verification

- Verified 2026-11-29: `tests/test_settings.py` rejects environments other than `dev` and `test`.
- Verified 2026-11-29: `tests/test_profiles.py` keeps the Airflow and local-LLM profiles mutually exclusive.
- To verify, Day 14: the demo reproduces from the README on this laptop.
