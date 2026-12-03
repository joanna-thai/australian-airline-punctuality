"""Portability guards: code must behave the same on Windows, macOS and Linux."""

import ast
from pathlib import Path

from groundtruth.paths import ROOT

TEXT_IO = {"read_text", "write_text", "open"}
NOT_TEXT = {"Image", "gzip"}  # Image.open and gzip.open are binary APIs
SOURCE_DIRS = ["src", "scripts", "tests", ".claude/hooks"]


def _is_binary_open(call: ast.Call) -> bool:
    """True for open(..., "rb"/"wb") style calls, which take no encoding."""
    values = [a.value for a in call.args if isinstance(a, ast.Constant)]
    values += [
        k.value.value
        for k in call.keywords
        if k.arg == "mode" and isinstance(k.value, ast.Constant)
    ]
    return any(isinstance(v, str) and "b" in v for v in values)


def test_text_io_always_sets_encoding():
    """Windows defaults to cp1252, so every text read/write must say encoding="utf-8".

    (A missing encoding broke the first Windows CI run on the dashboard's "▲" glyph.)
    """
    offenders = []
    for folder in SOURCE_DIRS:
        for path in (ROOT / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                    continue
                if node.func.attr not in TEXT_IO or _is_binary_open(node):
                    continue
                owner = node.func.value
                if isinstance(owner, ast.Name) and owner.id in NOT_TEXT:
                    continue
                if not any(k.arg == "encoding" for k in node.keywords):
                    offenders.append(f"{Path(path).relative_to(ROOT)}:{node.lineno}")
    assert not offenders, f"text I/O without encoding=: {offenders}"
