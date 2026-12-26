"""Expose the validated catalogue over loopback without any vehicle interfaces."""

import json
import sqlite3
import unicodedata
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query, Response

DATABASE = Path(__file__).resolve().parents[1] / "build/autotwin.sqlite"
app = FastAPI(title="AutoTwin L5", description="Local read-only inventory for simulation research.")


def folded(value: str) -> str:
    text = unicodedata.normalize("NFD", value.strip().casefold().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    # A request owns the connection so a rebuild can replace the file on Windows.
    try:
        with closing(sqlite3.connect(f"{DATABASE.as_uri()}?mode=ro", uri=True)) as db:
            db.create_function("folded", 1, folded, deterministic=True)
            yield db
    except sqlite3.DatabaseError as exc:
        raise HTTPException(503, "Catalogue unavailable. Run uv run python -m tools.build") from exc


def record(db: sqlite3.Connection, vehicle_id: str, node_id: str | None = None) -> str:
    if node_id is None:
        row = db.execute("SELECT document FROM vehicles WHERE id=?", (vehicle_id,)).fetchone()
    else:
        row = db.execute(
            "SELECT record FROM nodes WHERE vehicle_id=? AND id=?", (vehicle_id, node_id)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Catalogue record not found")
    return row[0]


@app.get("/health")
def health() -> dict[str, str | int]:
    with database() as db:
        count = db.execute("SELECT count(*) FROM vehicles").fetchone()[0]
    return {"status": "ok", "vehicles": count}


@app.get("/vehicles")
def vehicles(
    make: str | None = None, model: str | None = None, year: int | None = None
) -> list[dict[str, Any]]:
    """Match exact make, model and year, preserving the static index order and contents."""
    with database() as db:
        rows = db.execute("""SELECT json_extract(document,'$.vehicle'),
                              json_extract(document,'$.coverage') FROM vehicles ORDER BY rowid""")
        items = []
        for raw, coverage in rows:
            vehicle = json.loads(raw)
            if make and folded(vehicle["make"]) != folded(make):
                continue
            if model and folded(vehicle["model"]) != folded(model):
                continue
            if year is not None and vehicle["year"] != year:
                continue
            items.append({**vehicle, "coverage": json.loads(coverage)})
        return items


@app.get("/vehicles/{vehicle_id}")
def document(vehicle_id: str) -> Response:
    """Return the same UTF-8 JSON document as the static explorer."""
    with database() as db:
        return Response(record(db, vehicle_id), media_type="application/json")


@app.get("/vehicles/{vehicle_id}/nodes")
def nodes(
    vehicle_id: str,
    q: Annotated[str, Query(max_length=150)] = "",
    kind: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0, le=10_000_000)] = 0,
) -> list[dict[str, Any]]:
    """Search IDs or names in either language. Accents are optional."""
    with database() as db:
        if not db.execute("SELECT 1 FROM vehicles WHERE id=?", (vehicle_id,)).fetchone():
            raise HTTPException(404, "Vehicle not found")
        rows = db.execute(
            """SELECT record FROM nodes WHERE vehicle_id=? AND (? IS NULL OR kind=?)
               AND instr(folded(id || ' ' || name || ' ' || name_vi),?) > 0
               ORDER BY rowid LIMIT ? OFFSET ?""",
            (vehicle_id, kind, kind, folded(q), limit, offset),
        )
        return [json.loads(row[0]) for row in rows]


@app.get("/vehicles/{vehicle_id}/nodes/{node_id}")
def node(vehicle_id: str, node_id: str) -> Response:
    with database() as db:
        return Response(record(db, vehicle_id, node_id), media_type="application/json")


@app.get("/vehicles/{vehicle_id}/pins/{pin_id}/trace")
def trace(vehicle_id: str, pin_id: str) -> dict[str, Any]:
    """Follow only the actual wires attached to a pin. No inferred continuity through devices."""
    with database() as db:
        pin = json.loads(record(db, vehicle_id, pin_id))
        if pin["kind"] != "Pin":
            raise HTTPException(422, "Expected a Pin record")
        wires = db.execute(
            """SELECT record FROM nodes WHERE vehicle_id=? AND kind='Wire'
               AND ? IN (json_extract(record, '$.a'), json_extract(record, '$.b')) ORDER BY id""",
            (vehicle_id, pin_id),
        )
        edges = []
        for (raw,) in wires:
            wire = json.loads(raw)
            target = wire["b"] if wire["a"] == pin_id else wire["a"]
            edges.append({"wire": wire, "pin": json.loads(record(db, vehicle_id, target))})
        return {"pin": pin, "connections": edges}
