# ADR-0003: Data stores, roles and ownership

- Status: Accepted, 2026-11-29
- Changes from plan v2: dbt removed from R1; lineage declared in config

## Decision

Stores:
- One Postgres 18.7 container in the `core` profile, with three databases:
  - `platform`: the product's own state.
  - `source_app`: the synthetic application database whose schema changes.
  - `warehouse`: the pipeline's target.
- Airflow's metadata database is a separate Postgres 18.7 container in the `pipelines` profile. The platform never shares a database with the system it monitors.

Ownership is separated from use:
- `dataops_owner` owns every object in `platform`. Only the migration command uses it; no running service holds its credentials.
- Runtime roles own nothing and get explicit grants per table: `dataops_api`, `dataops_collector`, `dataops_investigator` and `dataops_executor`. A compromised service can't alter schemas, policies, grants or triggers.
- `src_reader` and `wh_reader` are read-only roles on `source_app` and `warehouse`. The collector uses both; the executor uses `src_reader` for schema metadata only.
- `pipeline_rw` is Airflow's connection: read on `source_app`, write on `warehouse`.
- The Postgres superuser is used only by the bootstrap step that creates roles and databases.

Data access:
- Migrations use Alembic with raw SQL (`op.execute`). The security-critical parts (RLS policies, grants and triggers) are SQL, and they're easier to review as SQL. SQLAlchemy is used only as Alembic's engine.
- Runtime queries use psycopg 3 with explicit, parameterised SQL. There's no ORM.

Lineage: R1 declares assets, edges and the columns each consumer reads in `config/lineage.yaml`, which is loaded into platform tables. dbt and parsed lineage are deferred (ADR-0001).

## Consequences

Sharing one Postgres instance is a development trade-off: a heavy source query can slow the platform. Production would separate them.

## Verification

To verify, Day 2:
- Migrations apply to an empty database as `dataops_owner`.
- Runtime roles can't create, alter or drop objects.
- The collector's roles can't write to `source_app` or `warehouse`.
