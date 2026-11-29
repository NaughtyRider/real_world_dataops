# ADR-0009: Airflow version and clear contract

- Status: Accepted, 2026-11-29
- Implements: corrections 3 and 5

## Decision

- **Pin.** `apache/airflow:3.3.2-python3.12@sha256:9df9c8be4096b9cc626bd7cb1f2b8c712eef66c59c615f8c7e6200871ca10bd1`, with `LocalExecutor` and the simple auth manager. Logins: `viewer` for the collector, `user` for the executor, `admin` for bootstrap only.
- **Bounded comparison.** On Day 13 the same contract suite runs once against `apache/airflow:3.4.0-python3.12@sha256:818f94affc5bd7ce0be0cc04f2ace09aa8382e65190a73a08881229ff32700cb`. It's timeboxed to 45 minutes and nothing else is explored. Its results are appended below.
- **Decision rule.** R1 stays on 3.3.2 unless 3.3.2 fails a safety-relevant contract test. 3.4.0's advantages feed R2 planning.

## Differences from source (read 2026-11-29)

| Behaviour | 3.3.2 | 3.4.0 |
|---|---|---|
| Request body | Unknown fields are rejected (`extra="forbid"`) | Same. Adds `task_instance_ids`, `task_group_id`, `keep_task_state` and loop fields |
| Defaults | `dry_run`, `only_failed` and `reset_dag_runs` are all `true` | Same |
| Authorization | Any clear, including a dry run, needs DAG write (role `user`). The simple auth manager has no per-DAG scope | Same auth manager code |
| Cleared task instance | Gets a new ID; `try_number` goes up when the scheduler queues it | Gets a new ID; `try_number` goes up during the clear |
| Stale selection | No compare-and-swap. The executor's dry run just before the clear narrows the race | `task_instance_ids` rejects executions that are no longer current (404 or 409) |
| Task state store | Untouched by a clear | Discarded unless `keep_task_state=true` |
| Unversioned-bundle runs | The scheduler moves unfinished task instances to the latest DAG version and adds tasks new in it | Not checked |

## Contract suite

The suite runs against live Airflow, using a dedicated probe DAG. It has two independent failing branches, a downstream task, a task that succeeds, and file flags that control the failures. The fixture creates several runs of it plus a second DAG. The harness reads Airflow's metadata database directly, not through the API, so nothing can hide behind API filtering.

- **C1, exact set (correction 5).** Snapshot every `task_instance` and `dag_run` row before and after clearing an approved set: one branch and its downstream task, in one run. Exactly the approved rows change. The other branch, the other runs and the other DAG keep the same IDs, states, try numbers, versions and timings, both straight after the clear and after the scheduler finishes.
- **C2, `reset_dag_runs` (correction 5).** With `true`, the finished run is requeued and the cleared tasks run. With `false`, the run stays failed and the cleared tasks stay unscheduled for a fixed wait. Both outcomes are recorded.
- **C3, payload behaviour.** An unknown field returns 422. Omitting `dry_run` changes nothing. Zero matches return 200 with zero entries. `prevent_running_task` with a running task returns 409. The `note` appears on the cleared task instances.
- **C4, task state store (correction 3).** An entry written before a clear survives it on 3.3.2. On 3.4.0 it's discarded by default and kept with `keep_task_state=true`. R1's executor requires zero entries regardless (ADR-0008).
- **C5, structural change.** A task is added to the DAG file after a failed run, then the run is cleared. The scheduler creates an unapproved task instance in the old run. This shows why ADR-0008 blocks structural changes.
- **C6, what creates a DAG version.** Three edits: a callable's body, an external SQL file, and a task's dependencies. For each, record whether a new DAG version appears and whether the source Airflow serves changes.

Schedule:
- C1–C3 run on Day 11, with the executor.
- C4–C6 run on Day 13, with the 3.4.0 comparison.
- C5 and C6 are second in the cut order (ADR-0001). If they're cut, the precondition still applies.

The fake Airflow used in unit tests replays responses recorded from these runs, so fake and real behaviour can't drift apart silently.

## Results

To be appended on Day 11 (C1–C3 on 3.3.2) and Day 13 (C4–C6, 3.4.0).
