# ADR-0002: Architecture and trust boundaries

- Status: Accepted, 2026-11-29

## Context

The platform uses an LLM to reason about data from systems it doesn't control. Model output and source content (logs, column comments, SQL) are both untrusted. Safety has to come from code and database permissions, not from instructions to the model.

## Decision

A modular monolith: one codebase and one image, run as four processes against one platform database.

```
 humans --token--> api    verifies JWT, loads roles from DB, tenant-scoped (RLS)
                    |
                    v
        platform DB (Postgres): state, evidence, actions, audit
           ^                  ^                         ^
           |                  |                         |
       collector          investigator               executor
       checks, incidents, LangGraph; reads only      approved actions only;
       request snapshots  the platform DB            own DB role, own Airflow login
           |                  |                         |
           | read-only        v                         | dry run, then clear
           |             LLM gateway --> Gemini | fake  |
           v                                            v
   source_app DB, warehouse DB, DAG folder,       Airflow API (demo only)
   Airflow API (viewer login)
```

| Process | Responsibility | Holds |
|---|---|---|
| api | Authentication, reads, human decisions | Runtime DB role; token verification key |
| collector | Snapshots, checks, incidents, evidence, request snapshots | Read-only source and warehouse roles; Airflow `viewer` login; read-only DAG folder |
| investigator | Investigation graph over stored evidence | LLM API key; tenant checkpoint roles (ADR-0005) |
| executor | Approved actions only | The only Airflow write login (`user`, demo instance); read-only source schema access; read-only DAG folder |

Principles:
1. The LLM is untrusted reasoning. It has no credentials, no database handles, and no authority to approve or execute.
2. Detection is deterministic. The LLM explains incidents; it never decides that one exists.
3. Evidence comes first. Code assigns a claim's status from stored evidence (ADR-0006).
4. Read-only by default. The only write to an external system is an approved, demo-only Airflow clear (ADR-0008).
5. The platform doesn't run on Airflow. Monitoring must survive the failure of what it monitors.
6. Work is processed at least once and writes are idempotent. There's no exactly-once machinery.

Rejected:
- Microservices: operational cost with no benefit for one developer on one laptop.
- An agent framework's built-in human-in-the-loop interrupt as the approval gate. Graph state is partly shaped by model output, so it can't be the source of truth for what executes.

## Consequences

The four processes are separated by credentials and database grants, not by deployment. A slow model call can't stall collection, and only the executor can write to Airflow.

## Verification

- To verify, Day 2: per-process database grants. Runtime roles own nothing and can't write where they shouldn't.
- To verify, Day 9: API permission tests from the RBAC matrix (ADR-0007).
- To verify, Day 11: only the executor's configuration contains the Airflow write login.
