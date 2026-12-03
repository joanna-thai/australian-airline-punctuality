"""Business-logic invariants on the built warehouse (integration tests)."""


def test_rates_are_proportions(warehouse):
    bad = warehouse.execute("""
        select count(*) from marts.mart_airline_benchmark_annual
        where on_time_arrival_rate not between 0 and 1 or cancellation_rate not between 0 and 1
    """).fetchone()[0]
    assert bad == 0


def test_mix_adjustment_is_zero_sum_ish(warehouse):
    """Flight-weighted mix-adjusted gaps across airlines on shared routes should net to ~0.

    Every airline is compared with its peers, so one airline's advantage is another's
    disadvantage. Leave-one-out weighting means it is not exactly zero, but it must be small.
    """
    net = warehouse.execute("""
        select sum(contested_arrivals_on_time - expected_arrivals_on_time)
               / sum(contested_sectors_flown)
        from marts.mart_airline_benchmark_annual
        where calendar_year = 2019
    """).fetchone()[0]
    assert abs(net) < 0.01


def test_ranks_are_dense_from_one(warehouse):
    rows = warehouse.execute("""
        select calendar_year, min(rank_raw), max(rank_raw), count(*) filter (where is_rankable)
        from marts.mart_airline_benchmark_annual group by 1
    """).fetchall()
    for _, lo, hi, n in rows:
        assert lo == 1 and hi <= n


def test_wilson_interval_contains_rate(warehouse):
    bad = warehouse.execute("""
        select count(*) from marts.mart_airline_benchmark_monthly
        where on_time_arrival_rate not between on_time_arrival_rate_ci_low
                                           and on_time_arrival_rate_ci_high
    """).fetchone()[0]
    assert bad == 0
