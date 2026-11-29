# ADR-0008: Remediation safety and approval binding

- Status: Accepted, 2026-11-29
- Extends: plan v2 §4 with correction 2 (approval bound to DAG code)

## Context

A rerun writes data and can't be undone. R1 has no rollback.

Findings from reading Airflow 3.3.2's source on 2026-11-29, to be confirmed by the contract tests in ADR-0009:
- **No bundle versioning.** `LocalDagBundle` doesn't support versioning, so runs record no bundle version. Tasks always execute the latest code on disk.
- **Stored source can go stale.** A new DAG version is created only when the serialized DAG changes. If only non-serialized code changes (a callable's body, a comment, possibly an external SQL file), `SerializedDagModel.write_dag` returns early and doesn't refresh the stored DAG source. Airflow's DAG version and stored source therefore can't prove which code will run.
- **The scheduler can add tasks to old runs.** For runs with no bundle version, it moves unfinished task instances to the latest DAG version and calls `verify_integrity`. That creates task instances for tasks that exist only in the latest version. A clear after a structural DAG change can therefore run tasks nobody approved.
- **Even a dry-run clear needs write permission.** Clearing, dry runs included, requires the Airflow `user` role, which only the executor holds.
- **`reset_dag_runs` decides whether anything reruns.** With `true`, the finished run goes back to queued, so the scheduler picks up the cleared tasks. With `false`, the run stays failed and the cleared tasks are likely never scheduled.
- **Clear ignores the task state store.** Retried and cleared tasks still see earlier entries. Airflow 3.4.0 discards them by default.

## Decision

### Gates retained from plan v2

1. Execution is off by default. A kill switch enables it only in the demo profile.
2. Only the demo instance can be targeted. The executor accepts only the Airflow URL fixed in its deployment configuration (not the database), and only DAGs tagged `demo`. No other Airflow credentials exist.
3. The allowlist lives in git. It holds the DAG ID, task IDs, the code paths behind them, one rerun per run, and a cooldown. No API can edit it.
4. Task idempotency is proven. Running each allowlisted task twice on unchanged source must leave identical warehouse state. No passing test, no allowlist entry.
5. Approval is independent. An operator requests and a different person approves; the AI can only propose. Two test users driven by one person demonstrate the mechanism, not real separation of duties.
6. Each approval allows one clear call, never resent automatically, with an explicit payload for the Airflow version in use.
7. An action is `verified` only when three things hold: the returned set equals the approved set, the tasks succeed within a timeout, and the failed data checks pass. Otherwise it goes to a human with a runbook.
8. Reruns aren't reversible and are never described as reversible.

### Precondition snapshot

The snapshot is canonical JSON, hashed with SHA-256.

| Group | Fields |
|---|---|
| Target | Airflow base URL, DAG ID, DAG-run ID, task IDs (sorted) |
| Execution | Task-instance IDs and states, DAG-run state, count of other active runs |
| DAG code | DAG version of the failed task instances; latest DAG version; bundle name and version; SHA-256 of the source Airflow serves; the platform's own SHA-256 over every file in the DAG folder |
| DAG structure | Task IDs and upstream dependencies of the latest DAG version |
| Data | Schema fingerprint of each source table the tasks read |
| Task state | Number of task-state-store entries per target task instance |
| Action | SHA-256 of the canonical clear payload |
| Policy | SHA-256 of the allowlist file; Airflow version |

When the snapshot is taken:
- **At request time, by the collector.** It has read-only access to Airflow, the source and the DAG folder. Task instances come from the run's task-instance list, because a dry run needs write permission.
- **Just before the clear, by the executor.** Its dry run must return exactly the snapshot's task-instance IDs.

An approval binds to the request snapshot's hash. Any difference at execution invalidates the approval and writes the changed fields to the audit log. A fresh request and approval are then required.

### Rules

- **Code binding.** The platform's fingerprint of the DAG folder is the authoritative code binding. Airflow's version and source facts are recorded and must also match, but they aren't trusted alone.
- **Unchanged structure.** The latest DAG version's task IDs must equal the failed run's task-instance task IDs. Its dependencies must equal those recorded when the incident opened. A new DAG version that leaves the graph unchanged is allowed before the request, since a SQL edit may create one (contract test C6 records which edits do). An added, removed or rewired task blocks the rerun; a structural change needs a new DAG run, which R1 doesn't do.
- **Demo DAG design.** The demo DAG keeps its SQL in files read at run time. A data-level patch then doesn't touch the DAG's structure.
- **Execution state.** Target task instances must be `failed` or `upstream_failed`, the DAG run must be `failed`, and no other run of the DAG may be queued or running. The task state store must be empty for every target.
- **Approval lifetime.** Approvals expire after 24 hours and are single-use. The approver must still be active at execution.
- **What the approver sees.** The canonical payload, the task-instance set, and a diff of the DAG folder between the incident's code snapshot and the current code. They approve a change they can read, not a hash.

### Clear payload for Airflow 3.3.2

Every flag is explicit. 3.3.2 rejects unknown fields, so 3.4.0-only fields such as `keep_task_state` are never sent to it.

```json
{"dry_run": false, "dag_run_id": "<approved>", "task_ids": ["<approved set>"],
 "only_failed": true, "only_running": false, "include_upstream": false,
 "include_downstream": false, "include_future": false, "include_past": false,
 "reset_dag_runs": true, "run_on_latest_version": false,
 "prevent_running_task": true, "note": "action:<id>"}
```

### Crash recovery (from plan v2)

The executor never sends a second clear. If it finds an action stuck in `executing`, it compares task-instance IDs:

| Observed | Meaning | Action |
|---|---|---|
| ID changed, note has our `action:<id>` | Our clear applied | Continue to verification |
| ID changed, no such note | Someone else acted | Stop for human review |
| ID unchanged | Not applied, or still in flight | Wait for the timeout, then hand to a human |

## Residual risk

With `LocalDagBundle`, a few seconds pass between the executor's final check and the worker loading code from disk. A file changed in that window would run unapproved. R1 accepts this risk for a demo-only target. Closing it needs a versioned bundle, such as a Git bundle where each run pins a commit, so the approval can bind to that commit.

## Verification

- To verify, Day 10, against fake Airflow:
  - A change in each snapshot group invalidates the approval: code file, DAG version, DAG structure, schema, task-instance ID or state, payload, allowlist, and state store.
  - Self-approval, expired approvals, reused approvals and approvers deactivated after approving are all rejected.
- To verify, Day 11, against fake Airflow: the executor is killed at four points (before intent, after intent, after the call, during verification). At most one clear takes effect.
- To verify, Days 11 and 13, against live Airflow: the clear contract tests in ADR-0009.
