"""Deployment boundary tests, using only local and fictitious sources."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from tools.build import build, load_catalog
from tools.test_catalog import OEM
from tools.validate import check


def put(data: Path, key: str, **fields: object) -> Path:
    path = data / "demo" / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    item = {**OEM, "id": key, "model": key, "notes": "Kiểm thử", **fields}
    path.write_text(json.dumps(item), encoding="utf-8")
    return path


def test_failed_validation_keeps_previous_build(tmp_path: Path) -> None:
    data, web, db = (tmp_path / name for name in ("data", "web", "twins.sqlite"))
    put(data, "z")
    put(data, "a", transmission="1-speed", powertrain="BEV")
    index = build(data, web, db, minimum=2)
    assert [item["id"] for item in index] == ["a", "z"]
    with closing(sqlite3.connect(db)) as con:
        documents = dict(con.execute("SELECT id, document FROM vehicles"))
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
        assert not con.execute("SELECT * FROM nodes").fetchall()
    assert set(documents) == {"a", "z"}
    for item in index:
        key = item["id"]
        assert (web / f"{key}.json").read_bytes() == documents[key].encode("utf-8")
        doc = json.loads(documents[key])
        assert {**doc["vehicle"], "coverage": doc["coverage"]} == item
        assert doc["vehicle"]["notes"] == "Kiểm thử"
        assert doc["coverage"]["verified"] > 0 and doc["coverage"]["unknown"] > 0
        assert doc["coverage"]["reference"] == doc["coverage"]["estimated"] == 0
        fields = {entry["field"] for entry in doc["unknown"]}
        assert len(fields) == len(doc["unknown"])
        assert ("mechanical.fuel" in fields) == (key == "z")
        assert ("mechanical.hv_battery" in fields) == (key == "a")

    previous = {p: p.read_bytes() for p in [db, *web.glob("*.json")]}
    put(data, "bad", transmission="MT")
    with pytest.raises(ValueError, match="transmission"):
        build(data, web, db)
    assert all(p.read_bytes() == raw for p, raw in previous.items())


@pytest.mark.parametrize(
    "change",
    [
        {"confidence": "estimated", "method": " "},
        {"source_url": "https://name:pass@example.org/source"},
        {"source_url": "https:///missing-host"},
        {"retrieved_at": "9999-01-01"},
        {"sources": [{"source_url": "https://example.org"}]},
    ],
)
def test_invalid_evidence_rejected(tmp_path: Path, change: dict) -> None:
    put(tmp_path, "demo", **change)
    with pytest.raises(ValueError):
        load_catalog(tmp_path)


def test_unknown_must_be_empty() -> None:
    missing = {
        "field": "trim",
        "confidence": "unknown",
        "source_url": None,
        "license": None,
        "retrieved_at": None,
    }
    check(missing, "Unknown")
    for field in ("source_url", "license", "retrieved_at", "value"):
        with pytest.raises(ValueError):
            check({**missing, field: "invented"}, "Unknown")


def test_id_matches_filename(tmp_path: Path) -> None:
    put(tmp_path, "demo", id="other")
    with pytest.raises(ValueError, match="filename"):
        load_catalog(tmp_path)


@pytest.mark.parametrize("key", ["lpt1", "com9", "index\n", "demo\n", "name/../path", "simulation"])
def test_ids_safe_for_windows_and_web(key: str) -> None:
    with pytest.raises(ValueError):
        check({**OEM, "id": key}, "Vehicle")


def test_rebuild_reproducible_and_removes_only_retired_output(tmp_path: Path) -> None:
    source = tmp_path / "data"
    web = tmp_path / "site"
    db = tmp_path / "build" / "catalog.sqlite"
    put(source, "demo")
    put(source, "manual")
    build(source, web, db)
    first = db.read_bytes()
    extra = web / "simulation.json"
    extra.write_text("{}", encoding="utf-8")
    build(source, web, db)
    assert first == db.read_bytes()
    (web / "manual.json").write_text("{}", encoding="utf-8")
    build(tmp_path / "empty", web, db)
    assert (source / "demo" / "demo.json").exists()
    assert not (web / "demo.json").exists()
    assert (web / "manual.json").read_bytes() == b"{}"
    assert extra.read_bytes() == b"{}"
    with closing(sqlite3.connect(db)) as con:
        assert not con.execute("SELECT * FROM vehicles").fetchall()
