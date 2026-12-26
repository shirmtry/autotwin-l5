"""In-memory contract fixtures. No test identities are included in published data."""

import json
import sqlite3
from contextlib import closing

import pytest

from tools.build import build, document, load_catalog, read
from tools.validate import (
    DEVICES,
    check,
    check_ids,
    electrical_links,
    mechanical_metrics,
)

PROJECT = {
    "source_url": "https://github.com/shirmtry/autotwin-l5",
    "confidence": "reference",
    "retrieved_at": "2026-01-01",
    "license": "Apache-2.0",
}
VEHICLE = {
    **PROJECT,
    "id": "unit-test",
    "make": "AutoTwin",
    "model": "Fixture",
    "year": 2026,
    "trim": "Test",
    "market": "Virtual",
    "engine": "Test",
    "transmission": "AT",
    "body": "sedan",
    "powertrain": "gasoline",
    "mass_kg": 100,
    "length_m": 4,
    "width_m": 2,
    "height_m": 1.8,
    "wheelbase_m": 2.8,
    "max_steer_rad": 0.5,
    "max_brake_n": 40,
    "max_drive_n": 20,
}
OEM = {
    **PROJECT,
    "confidence": "verified",
    "source_url": "https://example.org",
    "id": "unit-test",
    "make": "Test fixture",
    "model": "Fixture",
    "year": 2026,
    "trim": None,
    "market": "Virtual",
    "engine": None,
    "transmission": "AT",
    "body": "sedan",
    "powertrain": "gasoline",
}


@pytest.mark.parametrize("value", ["MT", "5MT", "Manual", "AMT", "manual", "1-speed", None])
def test_unsupported_transmission(value):
    with pytest.raises(ValueError, match="transmission|powertrain"):
        check({**OEM, "transmission": value}, "Vehicle")


@pytest.mark.parametrize("value", ["AT", "CVT", "DCT", "e-CVT", "1-speed"])
def test_automatic(value):
    check(
        {
            **OEM,
            "transmission": value,
            "powertrain": "BEV" if value == "1-speed" else "hybrid",
        },
        "Vehicle",
    )


@pytest.mark.parametrize(
    "change",
    [
        {"source_url": None},
        {"license": " "},
        {"retrieved_at": "2026-02-29"},
        {"confidence": "estimated"},
        {"confidence": "reference"},
        {"parts": []},
        {"id": "index"},
        {"id": "../outside"},
        {"notes": ""},
        {"sources": [PROJECT]},
    ],
)
def test_bad_source(change):
    with pytest.raises(ValueError):
        check({**OEM, **change}, "Vehicle")


def test_estimates_require_method_and_get_no_verified_credit():
    record = {**OEM, "confidence": "estimated", "method": "unit test only"}
    check(record, "Vehicle")
    result = document(record, [], [])
    assert result["coverage"]["verified"] == 0
    assert result["coverage"]["estimated"] > 0
    assert result["coverage"]["unknown"] > 0
    for unknown in result["unknown"]:
        check(unknown, "Unknown")


def test_empty_build_and_missing_pair(tmp_path):
    out, db = tmp_path / "site", tmp_path / "build/vehicles.sqlite"
    assert build(tmp_path, out, db) == []
    assert json.loads((out / "index.json").read_text()) == []
    with pytest.raises(ValueError, match="expected >= 1"):
        build(tmp_path / "empty", out, db, minimum=1)
    folder = tmp_path / "reference/mechanical"
    folder.mkdir(parents=True)
    (folder / "unpaired.json").write_text("{}")
    with pytest.raises(ValueError, match="unpaired"):
        load_catalog(tmp_path)


def test_oem_roundtrip_and_identity(tmp_path):
    data = tmp_path / "data"
    path = data / "fixture/unit-test.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({**OEM, "sources": [{**PROJECT, "confidence": "verified"}]}))
    out, db = tmp_path / "site", tmp_path / "test.sqlite"
    index = build(data, out, db, minimum=1)
    assert build(data, out, db) == index
    assert index == json.loads((out / "index.json").read_text())
    with closing(sqlite3.connect(db)) as connection:
        row = connection.execute("select document from vehicles where id='unit-test'").fetchone()
        assert row[0] == (out / "unit-test.json").read_text(encoding="utf-8")
        doc = json.loads(row[0])
        assert doc["mechanical"] == doc["electrical"] == []
        assert sum(doc["coverage"].values()) == pytest.approx(100)
        assert {"engine", "trim", "mechanical.cooling", "electrical.Wire"} <= {
            item["field"] for item in doc["unknown"]
        }
    (path.parent / "second.json").write_text(json.dumps({**OEM, "id": "second"}))
    with pytest.raises(ValueError, match="duplicate vehicle variant"):
        load_catalog(data)


@pytest.mark.parametrize("raw", ['{"id": 1, "id": 2}', '{"a":NaN}', '{"a":1e999}'])
def test_bad_json(raw, tmp_path):
    path = tmp_path / "malformed.json"
    path.write_text(raw)
    with pytest.raises(ValueError, match="duplicate JSON|non-finite"):
        read(path, "Vehicle")


def make_node(kind, key, **fields):
    return {**PROJECT, "kind": kind, "id": key, "name": key, "name_vi": key, **fields}


@pytest.fixture
def tree():
    material = {"material": "test", "quantity": 2, "size_m": [1, 1, 1]}
    hierarchy = [
        make_node("System", "S", parent=VEHICLE["id"], joint="bonded"),
        make_node("Assembly", "A", parent="S", joint="weld"),
        make_node("Part", "P", parent="A", joint="fastener", mass_kg=49, **material),
        make_node(
            "Fastener",
            "F",
            parent="P",
            joint="clip",
            type="clip",
            length_mm=4,
            thread=None,
            grade=None,
            torque_nm=None,
            mass_kg=1,
            **material,
        ),
    ]
    return [{**n, "xyz_m": [0, 0, 0]} for n in hierarchy]


def test_reference_mass_and_schema(tree):
    check({"vehicle": VEHICLE, "mechanical": tree}, "Mechanical")
    assert mechanical_metrics(VEHICLE, tree)["bom_mass_kg"] == 100
    tree[2]["mass_kg"] = 46.5
    assert mechanical_metrics(VEHICLE, tree)["mass_error_pct"] == 5
    tree[2]["mass_kg"] = 46.4
    with pytest.raises(ValueError, match="mass mismatch"):
        mechanical_metrics(VEHICLE, tree)
    tree[3]["type"] = "bolt"
    with pytest.raises(ValueError):
        check(tree[3], "MechanicalNode")


@pytest.mark.parametrize(
    "i,change,reason",
    [
        (1, {"parent": "A"}, "cycle"),
        (2, {"parent": "missing"}, "invalid parent"),
        (1, {"joint": "unknown"}, "unexplained joint"),
    ],
)
def test_tree_invalid(tree, i, change, reason):
    tree[i].update(change)
    with pytest.raises(ValueError, match=reason):
        mechanical_metrics(VEHICLE, tree)


def test_missing_fastener_and_duplicate_id(tree):
    tree.append({**tree[2], "id": "P2"})
    with pytest.raises(ValueError, match="missing fastener"):
        mechanical_metrics(VEHICLE, tree)
    with pytest.raises(ValueError, match="duplicate id"):
        check_ids([*tree, tree[0]])


@pytest.fixture
def harness():
    nodes = []
    for kind in sorted(DEVICES):
        rating = {"rating_a": 5} if kind in {"Fuse", "Relay"} else {}
        reason = {} if kind in {"ECU", "Sensor"} else {"open_reason": "spare"}
        nodes += [
            make_node(kind, kind, **rating),
            make_node("Connector", "c" + kind, device=kind),
            make_node("Pin", "p" + kind, connector="c" + kind, number="1", **reason),
        ]
    nodes += [
        make_node("Bus", "bus1", protocol="CAN", members=["ECU", "Sensor"]),
        make_node("Message", "m1", bus="bus1", sender="ECU"),
        make_node("Signal", "s1", message="m1", unit="m/s"),
        make_node("Wire", "w1", a="pECU", b="pSensor", area_mm2=1, color="red", length_m=1),
    ]
    return nodes


def test_electrical_schema_and_links(harness):
    check({"id": VEHICLE["id"], "electrical": harness}, "Electrical")
    electrical_links(harness)
    del harness[-1]["b"]
    with pytest.raises(ValueError, match="required property"):
        check(harness[-1], "ElectricalNode")


@pytest.mark.parametrize(
    "i,change,reason",
    [
        (-1, {"b": "missing"}, "invalid"),
        (-1, {"b": "pECU"}, "distinct"),
        (-2, {"message": "bus1"}, "invalid"),
        (-3, {"sender": "Fuse"}, "sender"),
        (-4, {"members": ["ECU", "pECU"]}, "invalid"),
    ],
)
def test_electrical_invalid(harness, i, change, reason):
    harness[i].update(change)
    with pytest.raises(ValueError, match=reason):
        electrical_links(harness)


def test_unexplained_pin(harness):
    del next(n for n in harness if n["id"] == "pGround")["open_reason"]
    with pytest.raises(ValueError, match="open_reason"):
        electrical_links(harness)
