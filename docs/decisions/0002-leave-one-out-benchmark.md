# ADR 0002: Leave-one-out peer benchmark for route-mix adjustment

**Status:** accepted (2026-12-03)

**Context.** Raw on-time rankings are confounded by route mix (Simpson's paradox). We need
a fair "who is better" metric that stays explainable to non-statisticians.

**Options considered.**
1. Raw rates: simple, but biased.
2. Regression with route and month fixed effects: rigorous, but hard to explain and
   recompute in DAX and the browser.
3. **Indirect standardisation against peers on the same route-month (leave-one-out)**.

**Decision.** Option 3. Expected on-time = the airline's flights x the peer rate on each
route-month. Gap = (actual - expected) / contested flights.

**Consequences.** Additive counts (`contested_*`, `expected_arrivals_on_time`) mean the metric
re-aggregates correctly for any period in SQL, DAX and JavaScript. Route-months without
peers are excluded. The flight-weighted net gap across airlines is close to zero (tested
in `tests/test_marts.py`).

**Amendment (2026-12-03, after independent QA review).** The `qa-auditor` failed the first
round of analyses on method, so the benchmark was extended:
- **Uncertainty.** Annual gaps now carry month-clustered standard errors and 95% intervals.
  Findings are stated only when the interval supports them.
- **Same-group peers.** Up to ~40% of a Qantas Group airline's peer benchmark can be its own
  sister airlines (38% for Qantas in 2025). A `rival_adjusted_gap` excludes same-group peers
  and is reported as a sensitivity check alongside every headline gap.
- **Ties.** `rank()` breaks near-ties arbitrarily; analyses report ties explicitly.
- **Small samples (second review).** With at most 12 month-clusters, intervals use Student t
  critical values instead of 1.96, and an airline-year needs at least 6 months of data to be
  ranked (previously Tigerair 2020 was ranked on 2 months).

**Known limitations.** Gaps are relative to each airline's own peer set, not a common scale.
Recording methods differ (ACARS for Qantas and Jetstar jets, manual for others).
**Future work:** a fixed-effects model (airline + route-month, weighted by flights) for a
common scale, with a bootstrap over months for intervals, kept alongside this metric for
explainability.
