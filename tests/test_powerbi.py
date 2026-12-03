"""Offline consistency checks for the generated Power BI project."""

import json
import re
from pathlib import Path

import pytest

from groundtruth import powerbi
from groundtruth.paths import MARTS_DIR

MODEL = powerbi.MODEL_DIR / "definition"
REPORT = powerbi.REPORT_DIR / "definition"


@pytest.fixture(scope="module")
def model_fields():
    if not (MODEL / "tables").exists() or not MARTS_DIR.exists():
        pytest.skip("run `uv run bench export && uv run bench powerbi` first")
    fields = {}
    for table in powerbi.TABLES:
        cols = {c for c, _ in powerbi.parquet_columns(table)}
        measures = {m.name for m in powerbi.MEASURES if m.table == table}
        fields[table] = cols | measures
    return fields


def test_every_visual_field_exists_in_model(model_fields):
    for path in REPORT.rglob("visual.json"):
        visual = json.loads(path.read_text(encoding="utf-8"))["visual"]
        for role in visual["query"]["queryState"].values():
            for proj in role["projections"]:
                ref = next(iter(proj["field"].values()))
                table, prop = ref["Expression"]["SourceRef"]["Entity"], ref["Property"]
                assert prop in model_fields[table], f"{path}: {table}[{prop}] not in model"


def test_every_dax_reference_resolves(model_fields):
    measure_names = {m.name for m in powerbi.MEASURES}
    for m in powerbi.MEASURES:
        for table, col in re.findall(r"'([^']+)'\[([^\]]+)\]", m.expression):
            assert col in model_fields[table], f"{m.name}: {table}[{col}] missing"
        bare = re.sub(r"'[^']+'\[[^\]]+\]", "", m.expression)
        for ref in re.findall(r"\[([^\]]+)\]", bare):
            assert ref in measure_names, f"{m.name}: measure [{ref}] missing"


def test_relationships_point_at_existing_columns(model_fields):
    for f_t, f_c, t_t, t_c in powerbi.RELATIONSHIPS:
        assert f_c in model_fields[f_t] and t_c in model_fields[t_t]


def test_no_measure_averages_a_rate():
    for m in powerbi.MEASURES:
        assert "AVERAGE" not in m.expression.upper(), f"{m.name} averages; sum counts instead"


def test_all_json_parses():
    for path in Path(powerbi.PBI_DIR).rglob("*"):
        if path.suffix in {".json", ".pbir", ".pbism", ".pbip"} or path.name == ".platform":
            json.loads(path.read_text(encoding="utf-8"))
