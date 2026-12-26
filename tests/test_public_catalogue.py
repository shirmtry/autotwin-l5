"""Acceptance tests at the source, static JSON, SQLite and HTTP boundaries."""

import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from httpx import ASGITransport, AsyncClient
from jsonschema import Draft202012Validator, FormatChecker

from api import main


def test_source_catalogue_and_sqlite_have_identical_content(catalogue):
    sources = catalogue.source
    reference = sources / "reference"
    identities = {p.stem: p for p in sources.glob("*/*.json")}
    trees = {p.stem: p for p in (reference / "mechanical").glob("*.json")}
    looms = {p.stem: p for p in (reference / "electrical").glob("*.json")}
    assert "ref-sedan" in trees and trees.keys() == looms.keys()
    assert trees.keys().isdisjoint(identities)
    assert set(catalogue.documents) == trees.keys() | identities.keys()
    assert len(catalogue.index) == len(catalogue.documents)
    with closing(sqlite3.connect(f"{catalogue.database.as_uri()}?mode=ro", uri=True)) as db:
        assert db.execute("pragma integrity_check").fetchall() == [("ok",)]
        assert db.execute("pragma foreign_key_check").fetchall() == []
        saved = dict(db.execute("select id, document from vehicles"))
        assert saved.keys() == catalogue.documents.keys()
        for summary in catalogue.index:
            key = summary["id"]
            doc = catalogue.documents[key]
            assert saved[key].encode() == (catalogue.public / f"{key}.json").read_bytes()
            assert summary == {**doc["vehicle"], "coverage": doc["coverage"]}
            if key in trees:
                assert json.loads(trees[key].read_bytes()) == {
                    "vehicle": doc["vehicle"],
                    "mechanical": doc["mechanical"],
                }
                assert json.loads(looms[key].read_bytes()) == {
                    "id": key,
                    "electrical": doc["electrical"],
                }
            else:
                assert json.loads(identities[key].read_bytes()) == doc["vehicle"]
                assert doc["electrical"] == doc["mechanical"] == []
                assert doc["unknown"]
            rows = db.execute(
                "SELECT id,kind,name,name_vi,record FROM nodes WHERE vehicle_id=?", (key,)
            ).fetchall()
            nodes = [*doc["mechanical"], *doc["electrical"]]
            assert len(rows) == len(nodes)
            assert {r[0]: (*r[1:4], json.loads(r[4])) for r in rows} == {
                n["id"]: (n["kind"], n["name"], n["name_vi"], n) for n in nodes
            }


def test_evidence_travels_with_every_record_and_gap(catalogue):
    for doc in catalogue.documents.values():
        vehicle = doc["vehicle"]
        assert vehicle["transmission"] in {"AT", "CVT", "DCT", "e-CVT", "1-speed"}
        records = [vehicle, *doc["mechanical"], *doc["electrical"], *doc["unknown"]]
        for item in [*records, *vehicle.get("sources", [])]:
            assert {"source_url", "license", "retrieved_at", "confidence"} <= item.keys()
            if item["confidence"] == "unknown":
                assert item == dict.fromkeys(("source_url", "license", "retrieved_at")) | {
                    "field": item["field"],
                    "confidence": "unknown",
                }
                continue
            source = urlsplit(item["source_url"])
            assert source.scheme == "https" and source.hostname
            assert item["license"].strip()
            assert date.fromisoformat(item["retrieved_at"]) <= date.today()
            if item["confidence"] == "estimated":
                assert item["method"].strip()
            if vehicle["confidence"] == "reference":
                assert item["confidence"] == "reference"
                assert source.hostname == "github.com"
                assert source.path.split("/")[1:3] == ["shirmtry", "autotwin-l5"]
                assert item["license"] == "Apache-2.0"
        counts = Counter(n["confidence"] for n in records)
        assert set(doc["coverage"]) == {"verified", "reference", "estimated", "unknown"}
        assert sum(doc["coverage"].values()) == pytest.approx(100, abs=2e-6)
        for label, pct in doc["coverage"].items():
            assert pct == pytest.approx(100 * counts[label] / len(records), abs=1e-6)


def test_public_schema_rejects_mutated_source_records(catalogue):
    # Validate the public schema as a third-party JSON consumer would, without Python wrappers.
    schema = json.loads(
        (Path(__file__).resolve().parents[1] / "schema/twin.schema.json").read_bytes()
    )
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    doc = catalogue.documents["ref-sedan"]
    vehicle = doc["vehicle"]
    bolt = next(n for n in doc["mechanical"] if n["kind"] == "Fastener" and n["thread"])
    wire = next(n for n in doc["electrical"] if n["kind"] == "Wire")
    tree = {"vehicle": vehicle, "mechanical": [bolt]}
    loom = {"id": vehicle["id"], "electrical": [wire]}
    # These fragments need only satisfy structural constraints, not graph closure.
    validator.validate(tree)
    validator.validate(loom)
    for field in (
        "source_url",
        "license",
        "retrieved_at",
        "confidence",
        "torque_nm",
        "grade",
        "thread",
    ):
        damaged = {k: v for k, v in bolt.items() if k != field}
        assert not validator.is_valid({**tree, "mechanical": [damaged]}), field
    for field in (
        "a",
        "b",
        "area_mm2",
        "length_m",
        "color",
        "source_url",
        "license",
        "retrieved_at",
        "confidence",
    ):
        damaged = {k: v for k, v in wire.items() if k != field}
        assert not validator.is_valid({**loom, "electrical": [damaged]}), field
    for transmission in ("MT", "6MT", "manual", "1-speed"):
        assert not validator.is_valid(
            {**tree, "vehicle": {**vehicle, "transmission": transmission}}
        )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_http_and_static_parity_with_real_records(catalogue, monkeypatch):
    monkeypatch.setattr(main, "DATABASE", catalogue.database)
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url="http://local.test"
    ) as http:
        assert (await http.get("/vehicles")).raise_for_status().json() == catalogue.index
        for key, doc in catalogue.documents.items():
            prefix = f"/vehicles/{key}"
            response = (await http.get(prefix)).raise_for_status()
            assert response.content == (catalogue.public / f"{key}.json").read_bytes()
            if not doc["mechanical"]:
                assert (await http.get(prefix + "/nodes")).raise_for_status().json() == []
                continue
            wires = [n for n in doc["electrical"] if n["kind"] == "Wire"]
            pins = {n["id"]: n for n in doc["electrical"] if n["kind"] == "Pin"}
            # Sample one actual wire per function and trace both endpoints through the API.
            samples = {w["details"]["role"]: w for w in wires}
            for wire in samples.values():
                for left, right in (("a", "b"), ("b", "a")):
                    source = wire[left]
                    trace = (
                        (await http.get(f"{prefix}/pins/{source}/trace")).raise_for_status().json()
                    )
                    assert trace == {
                        "pin": pins[source],
                        "connections": [{"wire": wire, "pin": pins[wire[right]]}],
                    }
            for key_pin, pin in pins.items():
                if "open_reason" in pin:
                    trace = (
                        (await http.get(f"{prefix}/pins/{key_pin}/trace")).raise_for_status().json()
                    )
                    assert trace == {"pin": pin, "connections": []}


@pytest.mark.anyio
async def test_real_part_search_in_both_languages_and_paged_hardware(catalogue, monkeypatch):
    monkeypatch.setattr(main, "DATABASE", catalogue.database)
    doc = catalogue.documents["ref-sedan"]
    path = "/vehicles/ref-sedan/nodes"
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url="http://local.test"
    ) as http:
        for query in ("CỬA TRƯỚC TRÁI", "cua truoc trai", "FRONT LEFT DOOR"):
            records = (
                (await http.get(path, params={"q": query, "kind": "Part"}))
                .raise_for_status()
                .json()
            )
            assert "m_door_fl" in {n["id"] for n in records}
        hardware = [n for n in doc["mechanical"] if n["kind"] == "Fastener"]
        received = []
        for offset in range(0, len(hardware), 200):
            page = await http.get(path, params={"kind": "Fastener", "limit": 200, "offset": offset})
            received.extend(page.raise_for_status().json())
        assert received == hardware
        assert (await http.delete(path + "/m_door_fl")).status_code == 405
