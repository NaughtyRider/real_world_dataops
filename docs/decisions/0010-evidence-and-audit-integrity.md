# ADR-0010: Evidence and audit integrity

- Status: Accepted, 2026-11-29
- Implements: correction 4

## Decision

The property is named **application-enforced immutability with tamper-evident integrity verification**. Nothing in R1 claims stronger protection.

### Application-enforced immutability

- `dataops_owner` owns the evidence and audit tables, and only migrations use it (ADR-0003).
- Runtime roles have `INSERT` and `SELECT` only on these tables.
- A trigger also rejects `UPDATE` and `DELETE`. It's a second check against a mistaken grant. It doesn't stop the owner, who can disable it.
- When evidence payloads expire, a separate `dataops_retention` role may replace them with a tombstone. The record, its hash and an audit entry remain.

### Tamper-evident integrity verification

- Each evidence item stores the SHA-256 of its canonical content, computed at insert.
- Each investigation's evidence manifest, its sorted item hashes, is sealed into the audit chain.
- Audit rows form a hash chain. Each row stores the previous row's hash and its own, both computed over canonical content.
- `scripts/verify_integrity.py` recomputes item hashes, manifests and the chain, and reports the first mismatch.
- The verifier can export the chain head (its hash and row count) to a file outside the database. Checking against an exported head detects any later change, including a consistent rewrite of the chain.

## Not claimed

R1 doesn't protect against the table owner, a database superuser, or anyone with access to the database files or backups. They can change rows and disable triggers.

Verification detects two kinds of change: those that don't recompute the hashes, and any change made after a head was exported. A consistent rewrite made before any export is undetectable in R1. Anchoring the head in an external append-only store is R2 work.

## Verification

To verify, Day 5 and Day 12:
- Runtime roles get permission errors on `UPDATE` and `DELETE` of evidence and audit rows.
- The verifier reports a row edited as the superuser.
- Checked against an exported head, the verifier reports a consistent rewrite of the chain made after the export.
