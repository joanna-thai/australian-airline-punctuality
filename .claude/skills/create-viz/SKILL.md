---
name: create-viz
description: Create a publication-quality static Python chart (matplotlib, PNG + SVG) in the house style, with a data-driven takeaway title, entity-consistent colours and direct labels. Use when the user asks for a chart, plot, graph or figure.
argument-hint: "<what the chart should show>"
---

# /create-viz <description>

Delegate to **data-viz-designer**.

1. **Pick the form from the data's job**
   | Job | Form |
   |---|---|
   | Change over time, <= 6 series | Line, direct-labelled (rolling 12 months for monthly rates) |
   | Ranking / comparison | Sorted horizontal bar, or dumbbell for before/after (raw vs adjusted) |
   | Part-to-whole over time, <= 4 parts | Stacked area |
   | Two time dimensions (month x year) | Heatmap, single-hue sequential |
   | One headline number | Not a chart: a stat in the text or a dashboard KPI tile |
2. **Get the data** with a query that returns exactly the plotted rows (`groundtruth.warehouse.query`).
3. **Write `chart_<name>()` in `src/groundtruth/viz.py`** using the helpers:
   `_titles(fig, title, subtitle)`, `_save(fig, name)`, `theme.airline_color()`,
   `theme.short()`, `spread_labels()`. Register it in `build_all()`.
4. **Title**: computed from the data (an f-string over the dataframe), stating the
   takeaway. Write it *after* printing the numbers. Subtitle: metric, population, period.
5. **Render and look**: `uv run bench viz`, then open the PNG. Check collisions,
   clipping, axis honesty (bars start at zero), and that the title is still true.
6. **Accessibility**: colour is never the only cue (labels carry identity); the palette
   is CVD-validated, so do not add new hues without re-validating.

Return the chart path(s) and the one-line takeaway.
