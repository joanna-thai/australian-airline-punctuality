"""Static charts (PNG + SVG) for the README, briefs and analyses. Behind `bench viz`.

Rules enforced here (see .claude/skills/create-viz/SKILL.md):
* Titles state the takeaway; subtitles state the measure, scope and source.
* One y-axis per chart, thin marks, recessive grid, direct labels instead of legends
  where there are <= 6 series.
* Colour follows the airline (theme.AIRLINE_COLORS), never rank.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, PercentFormatter

from groundtruth import theme
from groundtruth.paths import FIGURES_DIR
from groundtruth.warehouse import query

SOURCE = (
    "Source: BITRE Domestic Airlines On Time Performance (CC BY 3.0 AU). Analysis: Ground Truth."
)
MAJOR_AIRLINES = ["Qantas", "Virgin Australia", "Jetstar", "QantasLink", "Rex"]


def _style() -> None:
    plt.rcParams.update(
        {
            "svg.hashsalt": "ground-truth",  # stable SVG ids, so rebuilds do not dirty git
            "font.family": "sans-serif",
            "font.sans-serif": [*theme.FONT_STACK[3:], "DejaVu Sans"],
            "font.size": 10,
            "axes.edgecolor": theme.AXIS,
            "axes.labelcolor": theme.INK_SECONDARY,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": theme.GRID,
            "grid.linewidth": 0.8,
            "xtick.color": theme.INK_SECONDARY,
            "ytick.color": theme.INK_SECONDARY,
            "ytick.left": False,
            "figure.facecolor": theme.SURFACE,
            "axes.facecolor": theme.SURFACE,
            "savefig.facecolor": theme.SURFACE,
            "savefig.dpi": 200,
        }
    )


def _titles(fig, title: str, subtitle: str) -> None:
    """Title + subtitle, wrapped to the figure width; moves the plot down if they need room."""
    width_in, height_in = fig.get_size_inches()
    title = textwrap.fill(title, width=int(width_in * 9))
    subtitle = textwrap.fill(subtitle, width=int(width_in * 14))
    n_title, n_sub = title.count("\n") + 1, subtitle.count("\n") + 1
    fig.text(0.02, 0.97, title, fontsize=14, fontweight="bold", color=theme.INK, va="top")
    sub_y = 0.97 - (0.27 * n_title + 0.1) / height_in
    fig.text(
        0.02, sub_y, subtitle, fontsize=10, color=theme.INK_SECONDARY, va="top", linespacing=1.3
    )
    header_bottom = sub_y - (0.2 * n_sub + 0.3) / height_in
    fig.subplots_adjust(top=min(fig.subplotpars.top, header_bottom))
    fig.text(0.02, 0.015, SOURCE, fontsize=7.5, color=theme.INK_SECONDARY)


def _save(fig, name: str) -> list[Path]:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    paths = [FIGURES_DIR / f"{name}.png", FIGURES_DIR / f"{name}.svg"]
    for p in paths:
        fig.savefig(p, metadata={"Date": None} if p.suffix == ".svg" else None)
    plt.close(fig)
    return paths


def spread_labels(values: list[float], min_gap: float) -> list[float]:
    """Nudge label y-positions apart (keeping order) so direct labels never collide."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    placed = [0.0] * len(values)
    previous = None
    for i in order:
        y = values[i] if previous is None else max(values[i], previous + min_gap)
        placed[i] = previous = y
    shift = (max(placed) - max(values)) / 2 if placed else 0
    return [
        y - shift if y - shift >= v - min_gap * 2 else y
        for y, v in zip(placed, values, strict=True)
    ]


def latest_full_year() -> int:
    return int(
        query(
            "select max(calendar_year) from marts.mart_airline_benchmark_annual "
            "where not is_partial_year"
        ).iloc[0, 0]
    )


def chart_rank_shift(year: int | None = None) -> list[Path]:
    """Headline: raw gap vs industry against route-mix-adjusted gap (with 95% CI), per airline."""
    year = year or latest_full_year()
    df = query(f"""
        select airline, raw_gap_vs_industry * 100 as raw_pts, mix_adjusted_gap * 100 as adj_pts,
               mix_adjusted_gap_ci_low * 100 as lo_pts, mix_adjusted_gap_ci_high * 100 as hi_pts
        from marts.mart_airline_benchmark_annual
        where calendar_year = {year} and is_rankable
        order by mix_adjusted_gap
    """)
    fig, ax = plt.subplots(figsize=(9, 5.8))
    fig.subplots_adjust(left=0.22, right=0.95, top=0.72, bottom=0.15)
    ax.grid(axis="x", color=theme.GRID)
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color=theme.AXIS, linewidth=1)
    for i, row in enumerate(df.itertuples()):
        color = theme.airline_color(row.airline)
        ax.plot(
            [row.raw_pts, row.adj_pts],
            [i + 0.22, i + 0.22],
            color=theme.AXIS,
            linewidth=1,
            linestyle=(0, (1, 2)),
            zorder=1,
        )
        ax.plot(
            [row.lo_pts, row.hi_pts],
            [i, i],
            color=color,
            linewidth=2,
            zorder=2,
            solid_capstyle="round",
        )
        ax.scatter(
            row.raw_pts,
            i + 0.22,
            s=60,
            facecolor=theme.SURFACE,
            edgecolor=color,
            linewidth=2,
            zorder=3,
        )
        ax.scatter(
            row.adj_pts, i, s=80, color=color, edgecolor=theme.SURFACE, linewidth=2, zorder=4
        )
        ax.annotate(
            f"{row.adj_pts:+.1f} ({row.lo_pts:+.1f} to {row.hi_pts:+.1f})",
            (max(row.raw_pts, row.hi_pts), i),
            xytext=(10, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.5,
            color=theme.INK_SECONDARY,
        )
    ax.set_yticks(range(len(df)), [theme.short(a) for a in df.airline], color=theme.INK)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f} pts"))
    ax.set_xlabel("On-time arrival rate vs benchmark (percentage points)")
    xmin, xmax = ax.get_xlim()
    ax.set_xlim(xmin, xmax + 5)
    ax.scatter(
        [],
        [],
        s=60,
        facecolor=theme.SURFACE,
        edgecolor=theme.INK_SECONDARY,
        label="Raw: vs industry average",
    )
    ax.scatter(
        [],
        [],
        s=60,
        color=theme.INK_SECONDARY,
        label="Adjusted: vs peers on the same routes (95% CI)",
    )
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ahead = [theme.short(a) for a in df.loc[df.lo_pts > 0, "airline"]]
    hidden = [theme.short(a) for a in df.loc[(df.raw_pts >= 0) & (df.hi_pts < 0), "airline"]]
    parts = []
    if len(ahead) == 1:
        parts.append(f"only {ahead[0]} clearly beats peers on the same routes")
    elif ahead:
        parts.append(f"{' and '.join(ahead)} clearly beat peers on the same routes")
    else:
        parts.append("no airline clearly beats peers on the same routes")
    if hidden:
        verb = "looks" if len(hidden) == 1 else "look"
        parts.append(
            f"{' and '.join(hidden)} {verb} average raw but trail{'s' if len(hidden) == 1 else ''}"
        )
    _titles(
        fig,
        f"{year}: " + "; ".join(parts),
        f"{year}, BITRE competitive routes. Hollow = raw gap to industry average; filled = gap "
        "to other airlines on the same route-months, with month-clustered 95% interval.",
    )
    return _save(fig, "01_rank_shift_mix_adjusted")


def chart_otp_trend() -> list[Path]:
    """Rolling 12-month on-time arrival rate for the major airlines, 2004 onwards."""
    df = query("""
        select airline, month_start,
               sum(arrivals_on_time) over w / sum(sectors_flown) over w as rolling_rate,
               count(*) over w as months_in_window
        from marts.mart_airline_benchmark_monthly
        window w as (partition by airline order by month_start rows between 11 preceding and current row)
    """)
    df = df[df.airline.isin(MAJOR_AIRLINES) & (df.months_in_window == 12)]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(left=0.07, right=0.86, top=0.82, bottom=0.12)
    lasts = []
    for airline in MAJOR_AIRLINES:
        s = df[df.airline == airline].sort_values("month_start")
        ax.plot(s.month_start, s.rolling_rate, color=theme.airline_color(airline), linewidth=2)
        lasts.append((airline, s.iloc[-1]))
    label_y = spread_labels([last.rolling_rate for _, last in lasts], min_gap=0.016)
    for (airline, last), y in zip(lasts, label_y, strict=True):
        ax.annotate(
            f"{theme.short(airline)} {last.rolling_rate:.0%}",
            (last.month_start, last.rolling_rate),
            xytext=(last.month_start + pd.Timedelta(days=60), y),
            textcoords="data",
            va="center",
            fontsize=9,
            color=theme.INK,
        )
    ax.axvspan(
        pd.Timestamp("2020-03-01"), pd.Timestamp("2022-06-30"), color=theme.GRID, alpha=0.6, lw=0
    )
    ax.text(
        pd.Timestamp("2020-04-01"),
        0.955,
        "COVID\ndisruption",
        fontsize=8,
        color=theme.INK_SECONDARY,
        va="top",
    )
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_ylim(0.55, 0.97)
    _titles(
        fig,
        "Punctuality crashed in 2022 and is back to pre-COVID levels, not its mid-2010s peak",
        "On-time arrival rate (within 15 min of schedule), rolling 12 months, BITRE competitive routes",
    )
    return _save(fig, "02_on_time_trend")


def chart_group_share() -> list[Path]:
    """Stacked area of airline-group share of flights flown (whole networks)."""
    df = query("""
        select month_start, airline_group, any_value(group_share) as group_share
        from marts.mart_market_share_monthly group by all order by month_start
    """)
    wide = df.pivot(index="month_start", columns="airline_group", values="group_share").fillna(0)
    wide = wide[[g for g in theme.GROUP_ORDER if g in wide.columns]]
    wide = wide.rolling(3, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(left=0.07, right=0.80, top=0.82, bottom=0.12)
    ax.stackplot(
        wide.index,
        wide.T.values,
        colors=[theme.GROUP_COLORS[g] for g in wide.columns],
        edgecolor=theme.SURFACE,
        linewidth=0.6,
    )
    cumulative = wide.iloc[-1].cumsum()
    for g in wide.columns:
        mid = cumulative[g] - wide.iloc[-1][g] / 2
        ax.annotate(
            f"{g} {wide.iloc[-1][g]:.0%}",
            (wide.index[-1], mid),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
            color=theme.INK,
        )
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_ylim(0, 1)
    ax.set_xlim(wide.index[0], wide.index[-1])
    annual = (
        df.assign(year=df.month_start.dt.year).groupby(["year", "airline_group"]).group_share.mean()
    )
    qantas_now = annual.loc[(annual.index.get_level_values(0).max(), "Qantas Group")]
    rex = annual.xs("Rex Group", level=1)
    _titles(
        fig,
        f"Qantas Group flies {qantas_now:.0%} of reported flights; Rex's share fell from "
        f"{rex.loc[2019]:.0%} (2019) to {rex.iloc[-1]:.0%}",
        "Share of flights flown by BITRE-reporting airlines, whole networks, 3-month average",
    )
    return _save(fig, "03_group_share")


def chart_cancellations(year: int | None = None) -> list[Path]:
    """Cancellation rate by airline, latest full year, sorted, with industry reference."""
    year = year or latest_full_year()
    df = query(f"""
        select airline, cancellation_rate, industry_cancellation_rate
        from marts.mart_airline_benchmark_annual
        where calendar_year = {year} and is_rankable order by cancellation_rate
    """)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    fig.subplots_adjust(left=0.22, right=0.93, top=0.80, bottom=0.14)
    ax.grid(axis="x", color=theme.GRID)
    ax.grid(axis="y", visible=False)
    y = range(len(df))
    ax.barh(
        y,
        df.cancellation_rate,
        color=[theme.airline_color(a) for a in df.airline],
        height=0.6,
        edgecolor=theme.SURFACE,
        linewidth=2,
    )
    for i, v in zip(y, df.cancellation_rate, strict=True):
        ax.text(v, i, f"  {v:.1%}", va="center", fontsize=9, color=theme.INK)
    ind = df.industry_cancellation_rate.iloc[0]
    ax.axvline(ind, color=theme.INK_SECONDARY, linestyle=(0, (3, 3)), linewidth=1)
    ax.text(ind, len(df) - 0.4, f" Industry {ind:.1%}", fontsize=8.5, color=theme.INK_SECONDARY)
    ax.set_yticks(list(y), [theme.short(a) for a in df.airline], color=theme.INK)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    spread = df.cancellation_rate.max() / df.cancellation_rate.min()
    _titles(
        fig,
        f"In {year} the worst airline cancelled {spread:.1f}x as often as the best",
        f"Cancellations / sectors scheduled, {year}, BITRE competitive routes",
    )
    return _save(fig, "04_cancellations")


def chart_seasonality() -> list[Path]:
    """Heatmap of industry on-time rate by month-of-year x year."""
    df = query("""
        select calendar_year, month_number, sum(arrivals_on_time)::double / sum(sectors_flown) as rate
        from marts.mart_airline_benchmark_monthly m
        join marts.dim_month d using (month_start)
        group by all
    """)
    grid = df.pivot(index="month_number", columns="calendar_year", values="rate")
    fig, ax = plt.subplots(figsize=(11, 4.8))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.80, bottom=0.12)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("seq", theme.SEQUENTIAL_BLUE)
    im = ax.imshow(grid.values, aspect="auto", cmap=cmap, vmin=0.55, vmax=0.92)
    ax.set_xticks(range(len(grid.columns)), grid.columns, rotation=90, fontsize=8)
    ax.set_yticks(
        range(12),
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        fontsize=8,
    )
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, format=PercentFormatter(1, decimals=0))
    cbar.outline.set_visible(False)
    _titles(
        fig,
        "July and the Nov-Dec peak are the least punctual months; May is the best",
        "Industry on-time arrival rate by month and year, BITRE competitive routes (darker = more punctual)",
    )
    return _save(fig, "05_seasonality_heatmap")


def build_all() -> list[Path]:
    _style()
    paths: list[Path] = []
    for fn in (
        chart_rank_shift,
        chart_otp_trend,
        chart_group_share,
        chart_cancellations,
        chart_seasonality,
    ):
        paths += fn()
    return paths
