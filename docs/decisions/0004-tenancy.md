# ADR-0004: Tenancy model

- Status: Accepted, 2026-11-29
- Related: ADR-0005 (checkpoints), ADR-0007 (authorization), ADR-0010 (privileged roles)

## Decision

- R1 is deployed single-tenant. A second tenant exists only in tests, to prove the isolation boundaries.
- Every tenant-owned platform table has a `tenant_id` column and row-level security, enabled and forced. Runtime roles aren't table owners, so the policies always apply to them.
- The tenant is set per transaction with `SET LOCAL app.tenant_id`. Its value comes from the authenticated principal's database record, never from request bodies, URLs or model output.
- Resource IDs from clients are looked up under RLS, so another tenant's ID returns 404 rather than 403. The response doesn't reveal whether the resource exists.

What R1 claims: tenant-scoped access boundaries for the API, the platform tables and investigation checkpoints. Each is covered by cross-tenant tests.

What R1 doesn't claim: full multi-tenant isolation. Tenants would share one database instance, the same processes, one Airflow, and one LLM key and quota. There's no per-tenant encryption and no noisy-neighbour control. Table owners and superusers bypass RLS (ADR-0010).

## Verification

- To verify, Day 2: a session scoped to tenant B reads zero tenant-A rows from each tenant-owned table.
- To verify, Day 9: API requests for another tenant's incident, investigation or action return 404.
