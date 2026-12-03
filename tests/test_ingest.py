import gzip

import pytest

from groundtruth import ingest


def test_strip_blank_rows_drops_padding():
    text = "a,b\n1,2\n,,\n , \n"
    cleaned, header, rows = ingest._strip_blank_rows(text)
    assert header == ["a", "b"]
    assert rows == 1
    assert cleaned == "a,b\n1,2\n"


def test_schema_drift_is_loud():
    with pytest.raises(ingest.SchemaDriftError, match="Missing_Col"):
        ingest.check_columns(["A", "B"], ["A", "Missing_Col"], "demo")


def test_snapshot_is_deterministic(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "ROOT", tmp_path)
    target = tmp_path / "raw" / "demo.csv.gz"
    first = ingest.write_snapshot("demo", "http://example", "a,b\n1,2\n", target)
    bytes_1 = target.read_bytes()
    second = ingest.write_snapshot("demo", "http://example", "a,b\n1,2\n", target)
    assert target.read_bytes() == bytes_1, "same data must give identical gzip bytes"
    assert first.sha256 == second.sha256
    assert first.rows == 1
    assert gzip.decompress(bytes_1).decode() == "a,b\n1,2\n"


def test_filter_rows_keeps_matching_country():
    text = "iso_country,name\nAU,Sydney\nNZ,Auckland\n"
    assert ingest._filter_rows(text, "iso_country", "AU") == "iso_country,name\nAU,Sydney\n"
