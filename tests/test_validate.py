from groundtruth import validate


def test_claims_are_parsed_from_front_matter(tmp_path):
    doc = tmp_path / "a.md"
    doc.write_text(
        "---\ntitle: x\nclaims:\n  - id: c1\n    sql: select 1\n    expected: 1\n---\n# Body\n",
        encoding="utf-8",
    )
    claims = validate.load_claims(doc)
    assert claims == [{"id": "c1", "sql": "select 1", "expected": 1}]


def test_no_front_matter_means_no_claims(tmp_path):
    doc = tmp_path / "b.md"
    doc.write_text("# Just text\n", encoding="utf-8")
    assert validate.load_claims(doc) == []


def test_independent_recompute_matches_mart(warehouse):
    result = validate.check_independent_recompute(warehouse)
    assert result.passed, result.detail


def test_every_published_claim_holds(warehouse):
    failures = [r for r in validate.check_claims(warehouse) if not r.passed]
    assert not failures, [f"{r.check}: {r.detail}" for r in failures]
