"""Validate individual records and the links that cannot be checked with JSON Schema."""

import json
import math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema/twin.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
KINDS = SCHEMA["$defs"]["ElectricalNode"]["properties"]["kind"]["enum"]
DEVICES = {"ECU", "Sensor", "Actuator", "Splice", "Ground", "Fuse", "Relay"}
PARENTS = {
    "System": {"Vehicle"},
    "Assembly": {"System", "Assembly"},
    "Part": {"Assembly"},
    "Fastener": {"Part"},
}


def check(record: dict, definition: str) -> None:
    """Validate against a named definition without conflating errors in unrelated branches."""
    validator = VALIDATOR.evolve(schema=SCHEMA["$defs"][definition])
    error = next(validator.iter_errors(record), None)
    if error:
        path = ".".join(map(str, error.absolute_path)) or definition
        raise ValueError(f"{path}: {error.message[:350]}")


def check_origin(record: dict) -> None:
    url = urlsplit(record["source_url"])
    if not url.hostname or url.username is not None or url.password is not None:
        raise ValueError("invalid public source URL")
    if date.fromisoformat(record["retrieved_at"]) > date.today():
        raise ValueError("retrieved_at cannot be in the future")


def check_ids(records: list[dict]) -> None:
    ids = Counter(record["id"] for record in records)
    for key, count in ids.items():
        if count != 1:
            raise ValueError(f"duplicate id {key}")


def mechanical_metrics(vehicle: dict, nodes: list[dict]) -> dict:
    """Check typed parent links, reachability and attachment, then sum unit masses."""
    kinds = {n["id"]: n["kind"] for n in nodes}
    root = vehicle["id"]
    kinds[root] = "Vehicle"
    children = defaultdict(list)
    for node in nodes:
        key, parent = node["id"], node["parent"]
        if kinds.get(parent) not in PARENTS[node["kind"]]:
            raise ValueError(f"{key}: invalid parent {parent}")
        children[parent].append(key)
    reachable = set()
    stack = [root]
    while stack:
        key = stack.pop()
        reachable.add(key)
        stack.extend(children.get(key, []))
    if missing := kinds.keys() - reachable:
        raise ValueError(f"cycle or unreachable component at {min(missing)}")
    if missing := PARENTS.keys() - set(kinds.values()):
        raise ValueError(f"missing mechanical kind {min(missing)}")
    for node in nodes:
        key = node["id"]
        if node["kind"] in {"System", "Assembly"} and not children[key]:
            raise ValueError(f"{key}: empty {node['kind']}")
        method = node["joint"].strip().lower()
        if method in {"unknown", "none", "n/a", "?", "tbd"}:
            raise ValueError(f"{key}: unexplained joint")
        if method == "fastener" and not any(
            kinds[k] == "Fastener" for k in children[key]
        ):
            raise ValueError(f"{key}: missing fastener")
    if vehicle["wheelbase_m"] >= vehicle["length_m"]:
        raise ValueError("wheelbase exceeds vehicle envelope")
    mass = math.fsum(n["mass_kg"] * n["quantity"] for n in nodes if "mass_kg" in n)
    fraction = abs(mass - vehicle["mass_kg"]) / vehicle["mass_kg"]
    if fraction > 0.05 + 1e-12:
        raise ValueError(f"mass mismatch {fraction:.2%} exceeds 5%")
    return {"bom_mass_kg": round(mass, 6), "mass_error_pct": round(100 * fraction, 6)}


def electrical_links(nodes: list[dict]) -> None:
    """Reject dangling or mistyped links before power and voltage-drop analysis."""
    lookup = {node["id"]: node for node in nodes}
    if missing := set(KINDS) - {n["kind"] for n in nodes}:
        raise ValueError(f"missing electrical kind {min(missing)}")
    pins, endpoints, connectors, devices = set(), set(), set(), set()
    for node in nodes:
        key, kind = node["id"], node["kind"]

        def require(target, expected, key=key):
            if target not in lookup or lookup[target]["kind"] not in expected:
                raise ValueError(f"{key}: invalid {sorted(expected)} link {target}")
            return lookup[target]

        if kind == "Connector":
            require(node["device"], DEVICES)
            devices.add(node["device"])
        elif kind == "Pin":
            require(node["connector"], {"Connector"})
            connectors.add(node["connector"])
            pin = (node["connector"], node["number"])
            if pin in pins:
                raise ValueError(f"{key}: duplicate pin number {pin}")
            pins.add(pin)
        elif kind == "Wire":
            if node["a"] == node["b"]:
                raise ValueError(f"{key}: wire requires distinct endpoints")
            for end in (node["a"], node["b"]):
                require(end, {"Pin"})
                endpoints.add(end)
        elif kind == "Bus":
            for member in node["members"]:
                require(member, DEVICES)
        elif kind == "Message":
            bus = require(node["bus"], {"Bus"})
            if node["sender"] not in bus["members"]:
                raise ValueError(f"{key}: sender is not a bus member")
        elif kind == "Signal":
            require(node["message"], {"Message"})
    for key, node in lookup.items():
        kind = node["kind"]
        if kind == "Pin" and (key in endpoints) == ("open_reason" in node):
            raise ValueError(f"{key}: pin must be wired or have an open_reason")
        if kind == "Connector" and key not in connectors:
            raise ValueError(f"{key}: connector without pins")
        if kind in DEVICES and key not in devices:
            raise ValueError(f"{key}: device without connector")
