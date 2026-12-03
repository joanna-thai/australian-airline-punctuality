---
name: validate
description: QA an analysis, chart, dashboard or brief before sharing. Runs the automated gate (hashes, freshness, export parity, independent recompute, claim registry) and an independent qa-auditor review. Use before sharing, committing findings, or when asked to check, verify, QA or validate.
argument-hint: "[path to analysis/brief, default: everything]"
---

# /validate [target]

Two layers. Both must pass.

## Layer 1: automated gate (deterministic)
```bash
uv run bench validate
```
Checks: snapshot sha256 vs manifest, data freshness (<= 4 months old), Parquet row
parity with the warehouse, independent recompute of every airline-year on-time rate
from the raw CSV (bypassing dbt), and every `claims:` entry in `analyses/*.md`.
Writes `reports/validation_report.md`. Also run `uv run pytest -q` and
`uv run sqlfluff lint dbt/models` if code changed.

## Layer 2: independent review (judgement)
Spawn **qa-auditor** (read-only, did not author the work) with the target path(s).
It reproduces at least three numbers with its own SQL, checks definitions, periods,
sample sizes, chart titles, caveats and causal language, and returns
`VERDICT: PASS | PASS WITH FIXES | FAIL`.

For analyses that compare airlines or claim trends, also spawn
**statistical-methods-reviewer** in parallel.

## Outcome
- FAIL anywhere: fix (or send back to the author agent), then re-run both layers.
- PASS: set `status: validated` in the analysis front matter and report the verdict,
  check counts and any fixes applied.
