"""House style shared by static charts, the HTML dashboard and Power BI.

Colour follows the entity, never its rank: an airline keeps its colour in every chart,
whatever the filter. Slots come from a CVD-validated categorical palette in fixed order
(validated with the dataviz skill's validate_palette.js: adjacent CVD dE >= 11.8).
Several slots sit below 3:1 contrast on white, so every chart direct-labels its series.
"""

from __future__ import annotations

# Categorical slots, light mode, in validated order.
SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SLOTS_DARK = [
    "#338ced",
    "#e76624",
    "#00a888",
    "#d28e05",
    "#e24d8b",
    "#0aac23",
    "#9887ef",
    "#eb6263",
]
OTHER = "#9c9c9c"

AIRLINE_ORDER = [
    "Qantas",
    "Virgin Australia",
    "Jetstar",
    "QantasLink",
    "Rex",
    "Virgin Australia Regional Airlines",
    "Tigerair Australia",
    "Bonza",
]
AIRLINE_COLORS = dict(zip(AIRLINE_ORDER, SLOTS, strict=True))
AIRLINE_COLORS_DARK = dict(zip(AIRLINE_ORDER, SLOTS_DARK, strict=True))

GROUP_ORDER = ["Qantas Group", "Virgin Australia Group", "Rex Group", "Independent"]
GROUP_COLORS = dict(zip(GROUP_ORDER, SLOTS[:4], strict=True))

SHORT_NAMES = {
    "Virgin Australia Regional Airlines": "VARA",
    "Tigerair Australia": "Tigerair",
}

INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
SEQUENTIAL_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = {"negative": "#ec4647", "neutral": "#efefef", "positive": "#257de0"}
FONT_STACK = ["system-ui", "-apple-system", "Segoe UI", "Helvetica Neue", "Arial", "sans-serif"]


def airline_color(name: str) -> str:
    return AIRLINE_COLORS.get(name, OTHER)


def short(name: str) -> str:
    return SHORT_NAMES.get(name, name)
