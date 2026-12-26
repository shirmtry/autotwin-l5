"""Check the API at its SQLite boundary, keeping test vehicles away from the catalogue."""

import json
import sqlite3

import pytest
from httpx import ASGITransport, AsyncClient

from api import main
from tools.build import encode, write_database


def fixture_document(key: str, year: int) -> dict:
    def item(uid: str, vi: str, kind: str, **fields: str) -> dict:
        return {"id": uid, "name": kind, "name_vi": vi, "kind": kind, **fields}

    return {
        "vehicle": {"id": key, "make": "Demo", "model": "Studio", "year": year},
        "coverage": {"reference": 100},
        "mechanical": [item("brakes", "Phanh đĩa", "Part")],
        "electrical": [
            item("pin1", "Chân 1", "Pin"),
            item("pin2", "Chân 2", "Pin"),
            item("pin3", "Chân 3", "Pin", open_reason="unused"),
            item("lead", "Dây điện", "Wire", a="pin1", b="pin2"),
        ],
    }


pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path, monkeypatch):
    db = tmp_path / "test catalogue.sqlite"
    write_database(
        db, {k: encode(fixture_document(k, year)) for k, year in [("z", 2026), ("a", 2025)]}
    )
    monkeypatch.setattr(main, "DATABASE", db)
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url="http://autotwin.test"
    ) as http:
        yield http


async def test_catalogue_and_document(client):
    doc = fixture_document("z", 2026)
    assert (await client.get("/health")).json() == {"status": "ok", "vehicles": 2}
    assert [r["id"] for r in (await client.get("/vehicles")).json()] == ["z", "a"]
    assert (await client.get("/vehicles?make=deMo&year=2026&model=Studio")).json() == [
        {**doc["vehicle"], "coverage": doc["coverage"]}
    ]
    assert (await client.get("/vehicles?year=2040")).json() == []
    assert (await client.get("/vehicles/z")).content == encode(doc).encode("utf-8")
    assert (await client.get("/vehicles/absent")).status_code == 404
    assert (await client.get("/vehicles/absent/nodes")).status_code == 404
    assert (await client.get("/vehicles/a/nodes/absent")).status_code == 404


async def test_vietnamese_search_pagination_and_trace(client):
    prefix = "/vehicles/z"
    assert (await client.get(prefix + "/nodes?q=dia")).json()[0]["id"] == "brakes"
    assert (await client.get(prefix + "/nodes?q=dÂy Điện")).json()[0]["id"] == "lead"
    assert (await client.get(prefix + "/nodes?q=%25")).json() == []
    assert (await client.get(prefix + "/nodes?kind=Pin&offset=1&limit=1")).json() == [
        (await client.get(prefix + "/nodes/pin2")).json()
    ]
    assert (await client.get(prefix + "/nodes?limit=999")).status_code == 422
    assert (await client.get(prefix + "/pins/brakes/trace")).status_code == 422
    assert (await client.get(prefix + "/pins/pin3/trace")).json()["connections"] == []
    for source, target in [("pin1", "pin2"), ("pin2", "pin1")]:
        trace = (await client.get(prefix + f"/pins/{source}/trace")).json()
        assert trace["pin"]["id"] == source
        assert trace["connections"][0]["pin"]["id"] == target
        assert trace["connections"][0]["wire"]["id"] == "lead"


async def test_database_read_only_and_missing(client, tmp_path, monkeypatch):
    assert (await client.post("/vehicles", json={})).status_code == 405
    with main.database() as db:
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("CREATE TABLE example (x INTEGER)")
    path = tmp_path / "missing.sqlite"
    monkeypatch.setattr(main, "DATABASE", path)
    for url in ("/health", "/vehicles", "/vehicles/a"):
        response = await client.get(url)
        assert response.status_code == 503
        assert "tools.build" in json.loads(response.content)["detail"]
    assert not path.exists()
