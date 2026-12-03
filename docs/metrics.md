# Metric definitions

Single source of truth for every metric in SQL (`dbt/macros/metrics.sql`), Python and
Power BI DAX (`src/groundtruth/powerbi.py`). If you change a definition, change all three
and re-run `uv run bench all`.

**Golden rule: aggregate counts, then divide.** Never average a rate across months,
routes or airlines.

| Metric | Formula | Notes |
|---|---|---|
| On-time arrival rate | `arrivals_on_time / sectors_flown` | BITRE: arrived at the gate less than 15 min after schedule. Diverted and cancelled flights are never on time. |
| On-time departure rate | `departures_on_time / sectors_flown` | Same 15-minute rule at departure. |
| Cancellation rate | `cancellations / sectors_scheduled` | Denominator is **scheduled**, not flown. A cancellation is removal within 7 days of departure. |
| On time of scheduled | `arrivals_on_time / sectors_scheduled` | Traveller's view: a cancelled flight counts as a failure. Used in route analyses. |
| 95% confidence interval | Wilson score interval on (on-time, flown) | `wilson_lower` / `wilson_upper` macros. Assumes independent flights, so it understates real uncertainty (delays cluster by day). |
| Industry rate | Same formula over all airlines in the population and period | Not an average of airline rates. |
| Raw gap vs industry | `airline rate - industry rate` | Biased by route mix. |
| **Peer rate** (route-month) | `(route on-time - airline on-time) / (route flown - airline flown)` | Leave-one-out: the *other* airlines on the same route in the same month. |
| **Expected on-time** | `airline flown x peer rate`, summed over the airline's contested route-months | What the airline would have achieved at its peers' rates on its own flights. |
| **Mix-adjusted gap** | `(contested on-time - expected on-time) / contested flown` | Positive = beats peers on the same routes and months. Indirect standardisation against peers. |
| **Rival-adjusted gap** | as mix-adjusted gap, but the peer set excludes airlines in the same corporate group | Sensitivity check: Qantas is not benchmarked against Jetstar or QantasLink. Independents are each their own group. Columns `rival_*`, `expected_arrivals_on_time_vs_rivals`. |
| **Gap 95% interval** | `gap +/- t(n-1) x SE` (Student t, `t_critical_95` seed; 2.20 for 12 months), with `SE = sqrt(n/(n-1) x sum_m (excess_m - gap x contested_m)^2) / sum_m contested_m` | Month-clustered (cluster-robust) standard error of a ratio estimator, `excess_m = contested on-time_m - expected_m`. Treats each month as a cluster because delays are correlated within months. Columns `mix_adjusted_gap_se`, `_ci_low`, `_ci_high`, `rival_adjusted_gap_se`. |
| Contested | route-month where both the airline and at least one peer flew | Only contested flights enter the mix-adjusted gap. |
| Rankable | `sectors_flown >= 100 x months` and at least 6 months of data in the period (annual) | Ranks are null for smaller samples. Ranks use `rank()` and break near-ties arbitrarily: report airlines within 0.1 point (raw) or with overlapping intervals (adjusted) as tied. |
| Airline / group share | `airline (or group) flown / all reporting airlines' flown` (network totals) | Share of flights by BITRE-reporting airlines, not passengers or seats. |
| HHI | `sum((share x 100)^2)` per route-month | 0-10,000; above 2,500 is highly concentrated. |

## Populations

- **Competitive routes** (`fct_route_month` and the benchmark marts): routes BITRE publishes
  because two or more airlines compete and traffic is at least 8,000 passengers a month.
- **Whole network** (`fct_airline_network_month`, market share): each airline's "All Ports"
  totals as reported to BITRE.

## Why leave-one-out?

Comparing an airline with a route average that *includes itself* pulls the benchmark towards
the airline. Dominant carriers would look average by construction. Excluding the airline
from its own benchmark removes that bias. The cost is that route-months where the airline
flew alone are dropped from the adjusted comparison (they have no peers). This is why
"contested flights" are reported alongside the gap.

## Reading gaps responsibly

- **Clearly ahead / behind** means the 95% interval excludes zero.
- **Two airlines differ** only when their intervals do not overlap (conservative). Most
  year-by-year #1 vs #2 comparisons do not pass this test; do not award a "most punctual"
  title on a near-tie.
- **Not a common scale.** Each airline's gap is measured against its own peers on its own
  routes, so gaps answer "how does this airline compare with its competitors?", not "how
  far apart are airline A and airline B?". See ADR 0002.
