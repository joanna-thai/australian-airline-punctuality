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


def test_gap_interval_brackets_gap(warehouse):
    bad = warehouse.execute("""
        select count(*) from marts.mart_airline_benchmark_annual
        where mix_adjusted_gap_se is not null
          and (mix_adjusted_gap_se < 0
               or mix_adjusted_gap not between mix_adjusted_gap_ci_low and mix_adjusted_gap_ci_high)
    """).fetchone()[0]
    assert bad == 0


def test_cluster_se_matches_python(warehouse):
    """Recompute the month-clustered SE for one airline-year in Python and compare with SQL."""
    rows = warehouse.execute("""
        select contested_arrivals_on_time, expected_arrivals_on_time, contested_sectors_flown
        from marts.mart_airline_benchmark_monthly
        where airline = 'Qantas' and year(month_start) = 2025 and contested_sectors_flown > 0
    """).fetchall()
    gap = sum(c - e for c, e, _ in rows) / sum(n for *_, n in rows)
    k = len(rows)
    se = (k / (k - 1) * sum(((c - e) - gap * n) ** 2 for c, e, n in rows)) ** 0.5 / sum(
        n for *_, n in rows
    )
    sql_se = warehouse.execute("""
        select mix_adjusted_gap_se from marts.mart_airline_benchmark_annual
        where airline = 'Qantas' and calendar_year = 2025
    """).fetchone()[0]
    assert abs(se - sql_se) < 1e-9


def test_rival_gap_equals_peer_gap_for_independents(warehouse):
    """An airline with no sister airlines has the same peers and rivals."""
    diff = warehouse.execute("""
        select max(abs(b.mix_adjusted_gap - b.rival_adjusted_gap))
        from marts.mart_airline_benchmark_annual as b
        inner join marts.dim_airline as a on b.airline = a.airline
        where a.airline_group = 'Independent' and b.mix_adjusted_gap is not null
    """).fetchone()[0]
    assert diff is None or diff < 1e-12
