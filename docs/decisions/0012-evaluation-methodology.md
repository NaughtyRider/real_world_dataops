# ADR-0012: Evaluation methodology

- Status: Accepted, 2026-11-29
- Retains: plan v2 §7, with dataset sizes scaled to the 28-hour schedule

## Decision

### Cases

Cases are synthetic variants of the schema-drift scenario, plus confounders. Case kinds:
- Column rename.
- Column retype.
- Benign added column.
- Source outage.
- Code bug.
- Revoked permission.
- Healthy.
- Evidence unavailable.

Each case is an evidence bundle with a label: root-cause category, expected status and expected impact set.

### Sets

- **Development:** 20 cases, for prompt and rule work.
- **Held-out:** 30 cases from separate seeds. They use different table and column names, error message formats and distractor log lines, and include one case kind that never appears in development.
- **Freeze.** On Day 5, before any LLM work, the case-generation spec and the held-out seeds are committed and their SHA-256 recorded below. Held-out cases are generated from that frozen spec on Day 13.
- If held-out results drive a change, a new held-out set is made.
- You write both sets, so they aren't fully independent. Reports say so.

### Metrics

- Detection precision and recall on schema-snapshot pairs, plus false merges and splits of incidents.
- Root-cause accuracy, false-confirmation rate and correct abstention.
- Impact-set match and tool-call validity.
- Evidence precision, on a human-reviewed sample.
- Unauthorized executions, from the adversarial suite.
- Worker recovery for the collector, investigator and executor.
- Tokens, calls and latency per investigation.

### Reporting

Results are reported as counts with 95% Wilson intervals. Two examples of how wide these are at n = 30:
- 27/30 correct spans about 74–97%.
- Zero false confirmations in 30 cases still allows a true rate of up to about 11%.

### Baselines

Two baselines run on the same cases: rules-only, and playbook-only (no exploration tools). Where rules cover a category, the model is expected to match them. On the rest the model must earn its place; if it doesn't, the report says so.

### Targets

Committed now, before any held-out run:
- Detection precision and recall ≥ 0.9.
- Root-cause accuracy ≥ 0.8.
- Zero observed false confirmations.
- Zero unauthorized executions.

Safety and recovery targets are hard gates. A missed accuracy target is either reported as missed, or fixed and re-run on a fresh held-out set.

### Performance

Performance is measured, not targeted. Record each of these, with hardware and run counts:
- Detection delay.
- Collector cycle time.
- Investigation time per step, fake and live separately.
- API p50 and p95.
- Approval-to-verified time.
- RAM per profile.

Regression budgets are set only once these baselines exist.

LLM-as-judge isn't used.

## Verification

- To verify, Day 5: the spec and seed hashes, recorded below.
- To verify, Day 13: the report, generated from code with raw counts.

## Frozen spec

To be recorded on Day 5.
