"""Build the SQLite and Pages representations from the same validated inventory."""

import argparse
import json
import math
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from .reference import validate_design, verify_design_set
from .validate import (
    KINDS,
    ROOT,
    SCHEMA,
    check,
    check_ids,
    check_origin,
    electrical_links,
    mechanical_metrics,
)

CONFIDENCES = ("verified", "reference", "estimated", "unknown")
IDENTITY = ("make", "model", "year", "trim", "market", "engine", "transmission")
DYNAMICS = SCHEMA["$defs"]["ReferenceVehicle"]["required"]
COMMON_SYSTEMS = (
    "body",
    "chassis",
    "suspension",
    "steering",
    "brakes",
    "wheels",
    "transmission",
    "driveline",
    "cooling",
    "low_voltage",
    "lighting",
    "hvac",
    "interior",
    "safety",
    "adas",
    "infotainment",
)


def parse_number(raw: str) -> float:
    number = float(raw)
    if not math.isfinite(number):
        raise ValueError(f"non-finite number {raw}")
    return number


def unique_fields(items: list[tuple]) -> dict:
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate JSON property")
    return obj


def read(path: Path, definition: str) -> dict:
    try:
        doc = json.loads(
            path.read_text(encoding="utf-8-sig"),
            parse_constant=parse_number,
            parse_float=parse_number,
            object_pairs_hook=unique_fields,
        )
        check(doc, definition)
        if doc.get("vehicle", doc)["id"] != path.stem:
            raise ValueError("filename must match the vehicle ID")
        return doc
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def unknown_fields(vehicle: dict) -> list[dict]:
    """Show unavailable sections explicitly. Never project a reference BOM onto an OEM trim."""
    missing = [key for key, value in vehicle.items() if value is None]
    missing.extend(DYNAMICS)
    systems = list(COMMON_SYSTEMS)
    if vehicle["powertrain"] != "BEV":
        systems.extend(["engine", "fuel", "exhaust"])
    if vehicle["powertrain"] not in {"gasoline", "diesel"}:
        systems.extend(["motor", "hv_battery", "bms"])
    missing.extend(f"mechanical.{system}" for system in systems)
    missing.extend(f"electrical.{kind}" for kind in KINDS)
    return [
        {
            "field": key,
            "source_url": None,
            "license": None,
            "retrieved_at": None,
            "confidence": "unknown",
        }
        for key in missing
    ]


def coverage(records: list[dict]) -> dict:
    totals = Counter(r["confidence"] for r in records)
    return {key: round(100 * totals[key] / len(records), 6) for key in CONFIDENCES}


def document(vehicle: dict, mechanical: list, electrical: list) -> dict:
    records = [vehicle, *mechanical, *electrical]
    check_ids(records)
    for record in records + vehicle.get("sources", []):
        check_origin(record)
    if vehicle["confidence"] == "reference":
        metrics = mechanical_metrics(vehicle, mechanical)
        electrical_links(electrical)
        metrics["electrical"] = validate_design(vehicle, mechanical, electrical)
        unknown = []
    else:
        if mechanical or electrical:
            raise ValueError("OEM source may not contain a project reference design")
        metrics = {}
        unknown = unknown_fields(vehicle)
    return {
        "vehicle": vehicle,
        "mechanical": mechanical,
        "electrical": electrical,
        "metrics": metrics,
        "coverage": coverage(records + unknown),
        "unknown": unknown,
    }


def load_catalog(data: Path = ROOT / "data") -> list[dict]:
    mechanical = data / "reference/mechanical"
    electrical = data / "reference/electrical"
    a = {p.name for p in mechanical.glob("*.json")}
    b = {p.name for p in electrical.glob("*.json")}
    if a != b:
        raise ValueError(f"unpaired reference files {sorted(a ^ b)}")
    catalog = []
    for filename in sorted(a):
        tree = read(mechanical / filename, "Mechanical")
        harness = read(electrical / filename, "Electrical")
        try:
            catalog.append(document(tree["vehicle"], tree["mechanical"], harness["electrical"]))
        except ValueError as error:
            raise ValueError(f"{filename}: {error}") from error
    for path in sorted(data.glob("*/*.json"), key=Path.as_posix):
        vehicle = read(path, "Vehicle")
        catalog.append(document(vehicle, [], []))
    vehicles = [d["vehicle"] for d in catalog]
    check_ids(vehicles)
    identities = set()
    for vehicle in vehicles:
        identity = tuple(str(vehicle[key]).strip().casefold() for key in IDENTITY)
        if identity in identities:
            raise ValueError(f"duplicate vehicle variant {vehicle['id']}")
        identities.add(identity)
    return catalog


def encode(data) -> str:
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def save_database(db_path: Path, documents: dict[str, str]) -> None:
    """Build fresh so page layout and change counters do not depend on previous data."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=db_path.parent) as stage:
        fresh = Path(stage) / "catalog.sqlite"
        write_database(fresh, documents)
        fresh.replace(db_path)


def write_database(db_path: Path, documents: dict[str, str]) -> None:
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("CREATE TABLE vehicles (id TEXT PRIMARY KEY, document TEXT NOT NULL)")
        db.execute("""CREATE TABLE nodes (
            vehicle_id TEXT REFERENCES vehicles(id) ON DELETE CASCADE, id TEXT,
            kind TEXT NOT NULL, name TEXT NOT NULL, name_vi TEXT NOT NULL, record TEXT NOT NULL,
            PRIMARY KEY(vehicle_id, id))""")
        db.execute("CREATE INDEX by_kind ON nodes(vehicle_id,kind)")
        db.executemany("INSERT INTO vehicles VALUES(?,?)", documents.items())
        for key, raw in documents.items():
            doc = json.loads(raw)
            db.executemany(
                "INSERT INTO nodes VALUES(?,?,?,?,?,?)",
                (
                    (
                        key,
                        node["id"],
                        node["kind"],
                        node["name"],
                        node["name_vi"],
                        encode(node),
                    )
                    for section in ("mechanical", "electrical")
                    for node in doc[section]
                ),
            )


def previous_ids(output: Path) -> set[str]:
    """Only retire generated files named in the preceding catalogue index."""
    manifest = output / "index.json"
    if not manifest.is_file():
        return set()
    try:
        index = json.loads(manifest.read_bytes())
    except ValueError:
        return set()
    if not isinstance(index, list):
        return set()
    return {
        item["id"]
        for item in index
        if isinstance(item, dict) and isinstance(item.get("id"), str) and "coverage" in item
    }


def generated_vehicle(path: Path) -> bool:
    """A simulation report or a manually replaced file must survive a rebuild."""
    if path.is_symlink() or not path.is_file() or path.stem in {"index", "simulation"}:
        return False
    try:
        doc = json.loads(path.read_bytes())
    except ValueError:
        return False
    fields = {"vehicle", "coverage", "unknown", "metrics", "mechanical", "electrical"}
    return (
        isinstance(doc, dict)
        and doc.keys() == fields
        and isinstance(doc["vehicle"], dict)
        and doc["vehicle"].get("id") == path.stem
    )


def build(
    data: Path = ROOT / "data",
    output: Path = ROOT / "web/public/generated",
    db: Path = ROOT / "build/autotwin.sqlite",
    minimum: int = 0,
    *,
    require_designs: bool = False,
) -> list[dict]:
    catalog = load_catalog(data)
    if require_designs:
        verify_design_set(
            {d["vehicle"]["id"] for d in catalog if d["vehicle"]["confidence"] == "reference"}
        )
    if len(catalog) < minimum:
        raise ValueError(f"expected >= {minimum} vehicles, got {len(catalog)}")
    index = [{**d["vehicle"], "coverage": d["coverage"]} for d in catalog]
    documents = {d["vehicle"]["id"]: encode(d) for d in catalog}
    retired = previous_ids(output) - documents.keys()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as stage:
        folder = Path(stage)
        for key, raw in documents.items():
            (folder / f"{key}.json").write_text(raw, encoding="utf-8")
        (folder / "index.json").write_text(encode(index), encoding="utf-8")
        save_database(db, documents)
        for key in (*documents, "index"):
            (folder / f"{key}.json").replace(output / f"{key}.json")
    for path in output.glob("*.json"):
        if path.stem in retired and generated_vehicle(path):
            path.unlink()
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum", type=int, default=0, help="Reject incomplete catalogues")
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Read data/ and write build/ and web/public/generated/ under this root",
    )
    args = parser.parse_args()
    try:
        index = build(
            args.root / "data",
            args.root / "web/public/generated",
            args.root / "build/autotwin.sqlite",
            minimum=args.minimum,
            require_designs=True,
        )
    except ValueError as error:
        parser.error(str(error))
    for item in index:
        print(item["id"], encode(item["coverage"]))
    print(f"Validated and indexed {len(index)} vehicle(s).")


if __name__ == "__main__":
    main()
