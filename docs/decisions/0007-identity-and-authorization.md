# ADR-0007: Identity and authorization

- Status: Accepted, 2026-11-29
- Changes from plan v2: the `devauth` container is replaced by a command-line token minter

## Identity: controlled development tokens (Keycloak deferred)

- On first use, `scripts/devtoken.py` generates an RSA key pair into `.secrets/`, which is git-ignored. It mints 15-minute RS256 JWTs for fixed development users, including one in a second tenant.
- The API verifies tokens the way an OIDC resource server would:
  - Signature, checked against a JWKS document.
  - The `iss`, `aud`, `exp`, `nbf` and `kid` claims.
  - An algorithm allowlist containing only RS256.
- Today the JWKS is a file. Moving to a real identity provider changes configuration (issuer and JWKS URL), not verification code.
- This isn't an OIDC provider. It has no login flow, refresh tokens or discovery service.
- Tokens prove identity only. Roles, tenant and active status come from the platform database on every request, so revoking a user takes effect immediately rather than at token expiry.
- R1 settings accept only `dev` and `test` (ADR-0001), so the development issuer can never be trusted in a real environment.

## Authorization: RBAC matrix

| Permission | Viewer | Operator | Approver | Admin | Collector | Investigator | Executor |
|---|---|---|---|---|---|---|---|
| View incidents, hypotheses, impact | ✓ | ✓ | ✓ | – | – | own | – |
| View redacted evidence | ✓ | ✓ | ✓ | – | – | own | – |
| Start or cancel investigation | – | ✓ | – | – | auto | – | – |
| Create observations, incidents | – | – | – | – | ✓ | – | – |
| Insert evidence | – | – | – | – | ✓ | ✓ | – |
| Write hypotheses, proposals | – | – | – | – | – | ✓ | – |
| Apply metadata annotation | – | ✓ | – | – | – | – | – |
| Request execution | – | ✓ | – | – | – | – | – |
| Approve or reject | – | – | ✓* | – | – | – | – |
| Execute approved action | – | – | – | – | – | – | ✓ |
| Close incident | – | ✓ | – | – | – | – | – |
| Manage sources, users, roles | – | – | – | ✓ | – | – | – |
| Execution kill switch | – | – | – | ✓ | – | – | – |
| Read audit log | – | – | ✓ | ✓ | – | – | – |
| Edit evidence, audit or allowlist via the app | – | – | – | – | – | – | – |

\* Never their own request.

- Roles aren't hierarchical, and one person may hold several.
- Admin has no implicit access to evidence.
- An admin who creates a second identity to approve their own request is detectable in the audit log, not prevented.
- "Apply metadata annotation" stays in the matrix but has no R1 endpoint; annotation actions are deferred.

Enforcement is layered:
- An API permission check on each endpoint.
- Per-process database grants.
- RLS with `FORCE`.

Tests are written from this table, not generated from the implementation.

## Verification

To verify, Day 9:
- Every row and role in the table: allowed combinations succeed, and the rest return 403, or 404 across tenants.
- These tokens are all rejected:
  - Expired.
  - Not yet valid.
  - Wrong issuer.
  - Wrong audience.
  - `alg=none`.
  - HS256 signed with the public key.
  - Unknown `kid`.
  - Tampered payload.
  - Deactivated user.
