"""Validate every PBIR/PBIP JSON file against Microsoft's published JSON schemas.

Usage: uv run python scripts/validate_pbir_schemas.py [powerbi]
Needs internet (schemas are fetched from github.com/microsoft/json-schemas). Exit 1 on failure.
"""

import json
import pathlib
import sys
import urllib.request

from jsonschema import Draft7Validator, validators
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

CACHE = {}


def fetch(uri):
    url = uri.replace(
        "https://developer.microsoft.com/json-schemas/",
        "https://raw.githubusercontent.com/microsoft/json-schemas/main/",
    )
    if url not in CACHE:
        with urllib.request.urlopen(url, timeout=30) as r:
            CACHE[url] = json.load(r)
    return CACHE[url]


def retrieve(uri):
    return Resource.from_contents(fetch(uri), default_specification=DRAFT7)


registry = Registry(retrieve=retrieve)
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "powerbi")
ok = bad = 0
PATTERNS = ("*.json", "*.pbir", "*.pbism", "*.pbip", ".platform")
for f in sorted(path for pattern in PATTERNS for path in root.rglob(pattern)):
    doc = json.loads(f.read_text(encoding="utf-8"))
    uri = doc.get("$schema")
    if not uri:
        print("SKIP (no $schema)", f)
        continue
    schema = fetch(uri)
    cls = validators.validator_for(schema, default=Draft7Validator)
    v = cls(schema, registry=registry)
    errs = sorted(v.iter_errors(doc), key=lambda e: list(e.path))
    if errs:
        bad += 1
        print("FAIL", f)
        for e in errs[:5]:
            print("   ", list(e.path), e.message[:300])
    else:
        ok += 1
print(f"{ok} valid, {bad} invalid")
sys.exit(1 if bad else 0)
