# ADR 0001: DuckDB + dbt as the warehouse

**Status:** accepted (2026-12-03)

**Context.** The project must run identically on any laptop, in CI and in a dev container,
with no server and no credentials, and must showcase production-grade SQL practice.

**Decision.** DuckDB as an embedded file warehouse; dbt-duckdb for modelling, testing,
contracts and documentation. Raw files are read in place with `read_csv` through dbt sources.

**Consequences.** Zero-install SQL (pip-installed), 85 tests in ~6 s, portable lineage and docs.
DuckDB allows a single writer: dbt runs in a subprocess so the lock is released before
export. Generic tests are project-local so no `dbt deps` network call is needed.
