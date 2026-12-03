# Data quality log

Issues found by `/explore-data`, dbt tests and validation, and how each is handled.
Newest first. Never fix data by editing `data/raw/`.

| Date | Issue | Rows affected | Handling |
|---|---|---|---|
| 2026-12-03 | **Findings overturned by the independent QA review.** (1) "Smaller operators filled Rex's gap" came from new airlines starting to report, not new flying; on a constant set of reporters Qantas Group's share rose (59.8% to 62.1%). (2) "Raw #1 differs in 11 of 22 years" was true but mostly within noise; only 2 years are statistically clear. (3) Sydney-Melbourne "Jetstar leads" rested on 0.1-0.3 point differences. | 3 analyses | Rewritten with constant-reporter shares, month-clustered intervals, a rival-only benchmark and explicit ties. Also caught by `bench validate` during the rewrite: two mistyped numbers (64.1% for 62.1%; 4.9 for 4.8). |
| 2026-12-03 | **Pre-written chart titles were false.** Two titles drafted before looking at the data ("duopoly tightened after Rex and Bonza left"; "punctuality has only partly recovered") contradicted the numbers (Qantas + Virgin share 87.1% in 2019 vs 86.3% in 2026; 2026 YTD on-time rate 78.4% vs 77.5% in 2019). | 2 charts | Titles are now computed from data in `viz.py`. AGENTS.md rule 4: write titles after the numbers. |
| 2026-12-03 | More on-time flights than flights flown (e.g. Qantas, Darwin-Sydney, Aug 2004: 40 on time of 39 flown). Found by the `accepted_range` test on the peer rate. | 2 rows | Capped at sectors flown in `int_otp__enriched`; flagged `has_capped_on_time_count`. |
| 2026-12-03 | Airline rows do not sum to BITRE's "All Airlines" route total. | 5 route-months of ~30,700 | Warn-level dbt test `assert_route_totals_reconcile_to_bitre`; the marts use airline rows consistently. |
| 2026-12-03 | `scheduled != flown + cancellations` | 35 rows | Warn-level test `assert_flow_identity_mostly_holds` (fails above 200). Upstream issue; rates use the published counts. |
| 2026-12-03 | `flown != on time + delayed` (diversions or reporting gaps) | ~54 rows | Exposed as `arrivals_unclassified`; not dropped. |
| 2026-12-03 | Airline label variants: `virgin Australia` (lower case, 2023-05 to 2023-10), `MacAir`/`Macair`, `Skytrans`/`Skytrans Australia`, `Regional Express` -> `Rex Airlines` (2021-07). | 6 labels | Mapped to canonical airlines in `dbt/seeds/airline_map.csv`; `relationships` test fails on any new unmapped label. |
| 2026-12-03 | Trailing blank rows (`,,,,`) at the end of the BITRE CSV. | 588 rows | Stripped during ingest before the snapshot is written. |
| 2026-12-03 | New reporting airlines over time (Hinterland 2024-03, SmartLynx 2025). | n/a | Caveat on all market-share analysis: share changes can reflect reporting coverage, not flying. |
