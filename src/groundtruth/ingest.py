"""Download upstream sources into versioned, compressed snapshots under data/raw/.

Design rules:
* Raw data is never edited. Cleaning happens in dbt staging models.
* Each snapshot has a manifest entry (source URL, sha256, row count, timestamp) so
  every number in the project can be traced back to an exact upstream file.
* Schema drift fails loudly: if upstream renames a column we stop before dbt runs.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from groundtruth.paths import HTTP_TIMEOUT, RAW_DIR, ROOT, load_sources

MANIFEST_PATH = RAW_DIR / "manifest.json"
USER_AGENT = "ground-truth-analytics/1.0 (+open-data research project)"


class SchemaDriftError(RuntimeError):
    """Raised when an upstream file no longer has the columns we expect."""


@dataclass
class SnapshotRecord:
    source: str
    url: str
    snapshot: str
    sha256: str
    rows: int
    bytes_uncompressed: int
    downloaded_at: str


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=HTTP_TIMEOUT, follow_redirects=True, headers={"User-Agent": USER_AGENT}
    )


def resolve_bitre_url(cfg: dict) -> str:
    """Ask the data.gov.au CKAN API for the current CSV URL; fall back to config."""
    try:
        with _client() as client:
            resp = client.get(cfg["ckan_package_api"])
            resp.raise_for_status()
            for res in resp.json()["result"]["resources"]:
                if cfg["resource_name_contains"].lower() in res["name"].lower():
                    return res["url"]
    except (httpx.HTTPError, KeyError, ValueError):
        pass
    return cfg["fallback_url"]


def check_columns(header: list[str], expected: list[str], source: str) -> None:
    missing = [c for c in expected if c not in header]
    if missing:
        raise SchemaDriftError(
            f"{source}: upstream file is missing expected columns {missing}. "
            "Update config/sources.yaml and the staging model before re-running."
        )


def _strip_blank_rows(text: str) -> tuple[str, list[str], int]:
    """Drop trailing all-empty rows (the BITRE CSV pads with ',,,,'). Return text, header, rows."""
    reader = csv.reader(io.StringIO(text))
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue(), rows[0], len(rows) - 1


def _filter_rows(text: str, column: str, value: str) -> str:
    reader = csv.DictReader(io.StringIO(text))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        if row[column] == value:
            writer.writerow(row)
    return out.getvalue()


def write_snapshot(source: str, url: str, text: str, snapshot: Path) -> SnapshotRecord:
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    payload = text.encode("utf-8")
    # mtime=0 keeps the gzip bytes deterministic, so unchanged data = unchanged git blob.
    with snapshot.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(payload)
    rows = sum(1 for _ in csv.reader(io.StringIO(text))) - 1
    return SnapshotRecord(
        source=source,
        url=url,
        snapshot=snapshot.relative_to(ROOT).as_posix(),
        sha256=hashlib.sha256(payload).hexdigest(),
        rows=rows,
        bytes_uncompressed=len(payload),
        downloaded_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )


def fetch_text(url: str) -> str:
    with _client() as client:
        resp = client.get(url)
        resp.raise_for_status()
        # BITRE notes use cp1252 dashes; decode leniently and keep data columns intact.
        return resp.content.decode("utf-8-sig", errors="replace")


def ingest_bitre(cfg: dict) -> SnapshotRecord:
    url = resolve_bitre_url(cfg)
    text, header, _ = _strip_blank_rows(fetch_text(url))
    check_columns(header, cfg["expected_columns"], "bitre_otp")
    return write_snapshot("bitre_otp", url, text, ROOT / cfg["snapshot"])


def ingest_ourairports(cfg: dict) -> SnapshotRecord:
    text = fetch_text(cfg["url"])
    header = next(csv.reader(io.StringIO(text)))
    check_columns(header, cfg["expected_columns"], "ourairports")
    ((col, val),) = cfg["filter"].items()
    return write_snapshot(
        "ourairports", cfg["url"], _filter_rows(text, col, val), ROOT / cfg["snapshot"]
    )


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def run(offline: bool = False) -> list[SnapshotRecord]:
    """Refresh all snapshots. With offline=True, only verify existing snapshots exist."""
    sources = load_sources()
    if offline:
        missing = [s for s, c in sources.items() if not (ROOT / c["snapshot"]).exists()]
        if missing:
            raise FileNotFoundError(f"Offline mode but snapshots missing for: {missing}")
        return []

    records = [ingest_bitre(sources["bitre_otp"]), ingest_ourairports(sources["ourairports"])]
    manifest = load_manifest()
    for rec in records:
        manifest[rec.source] = asdict(rec)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return records
