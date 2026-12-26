"""Mutation tests on the published pin-to-pin inventory, plus hand-calculated checks."""

import json
from collections import Counter
from pathlib import Path

import pytest

from tools.validate import KINDS, check

from .design import DESIGNS
from .generate import ROOT, build, encode, publish
from .validate import validate, validate_geometry

CAR = {"id": "ref-sedan"}


@pytest.fixture
def nodes() -> list[dict]:
    return json.loads((ROOT / "ref-sedan.json").read_bytes())["electrical"]


def find(items: list[dict], key: str) -> dict:
    return next(item for item in items if item["id"] == key)


def test_sedan_node_inventory(nodes: list[dict]) -> None:
    doc = {"id": CAR["id"], "electrical": nodes}
    check(doc, "Electrical")
    assert encode(build(DESIGNS[CAR["id"]])) == (ROOT / "ref-sedan.json").read_bytes()
    assert {n["kind"] for n in nodes} == set(KINDS)
    assert {n["confidence"] for n in nodes} == {"reference"}
    assert {n["license"] for n in nodes} == {"Apache-2.0"}
    assert all(
        n["details"]["part"].startswith("m_")
        for n in nodes
        if n["kind"] not in {"Message", "Signal", "Bus"}
    )
    counts = Counter(n["kind"] for n in nodes)
    assert counts["Wire"] == 168 and counts["Pin"] == 337 and counts["Fuse"] == 17
    assert counts["Signal"] == counts["Message"] == 40
    assert counts["Bus"] == 9
    pins = {n["id"] for n in nodes if n["kind"] == "Pin" and "open_reason" not in n}
    used = Counter(n[side] for n in nodes if n["kind"] == "Wire" for side in ("a", "b"))
    assert used == Counter(pins)
    assert {n["protocol"] for n in nodes if n["kind"] == "Bus"} == {
        "CAN",
        "LIN",
        "Automotive Ethernet",
    }


def test_sedan_energy_accounting(nodes: list[dict]) -> None:
    metrics = validate(CAR, nodes)
    assert metrics == validate(CAR, list(reversed(nodes)))
    assert metrics["wire_count"] == 168
    assert metrics["channel_count"] == 2
    assert metrics["circuit_count"] == 17
    assert metrics["total_power_w"] == pytest.approx(94.94 * 13.6 + 28.66 * 12.8)
    assert metrics["available_power_w"] == pytest.approx(135 * 13.6 + 50 * 12.8)
    assert metrics["headroom_w"] == pytest.approx(817.968)
    assert metrics["max_voltage_drop_pct"] <= 5
    assert all(x["headroom_w"] > 0 for x in metrics["channels"])
    # Independent energy balance at every load terminal, including relay coils.
    delivered = sum(
        v * (find(nodes, key)["details"]["coil_a" if key.startswith("e_relay") else "current_a"])
        for c in metrics["circuits"]
        for key, v in c["terminal_v"].items()
    )
    assert metrics["total_power_w"] - delivered == pytest.approx(metrics["wire_loss_w"], abs=0.0001)


def test_sedan_return_and_shared_path_drop(nodes: list[dict]) -> None:
    circuits = validate(CAR, nodes)["circuits"]
    shared = 0.021 / 1.5 * (2 * 0.48 + 0.15) * (0.8 + 2 + 0.85 + 0.3)
    # The other sensor loads affect the shared trunk, not the camera's own pair.
    camera_drop = 0.021 / 1.5 * 2 * 2.45 * 0.8
    assert find(circuits, "e_fuse_vision")["terminal_v"]["e_camera"] == pytest.approx(
        13.6 - shared - camera_drop, abs=1e-6
    )
    fuel = find(circuits, "e_fuse_fuel")
    assert fuel["current_a"] == 5.1
    pump_drop = 0.021 / 2.5 * ((2 * 0.48 + 0.12) * 5.1 + (0.15 + 2 * 3.95) * 5)
    assert fuel["drop_v"] == pytest.approx(pump_drop, abs=1e-6)
    # A one-metre extension of the return adds exactly one conductor's drop.
    find(nodes, "e_wire_return_pump")["length_m"] += 1
    updated = find(validate(CAR, nodes)["circuits"], "e_fuse_fuel")
    assert updated["drop_v"] == pytest.approx(pump_drop + 0.021 / 2.5 * 5, abs=1e-6)


@pytest.mark.parametrize(
    ("key", "field", "bad", "error"),
    [
        ("e_wire_supply_camera", "area_mm2", 0.35, "ampacity"),
        ("e_wire_return_camera", "area_mm2", 0.5, "ampacity"),
        ("e_wire_feed_stop_a", "area_mm2", 0.5, "ampacity"),
        ("e_wire_ground_standby", "area_mm2", 0.35, "ampacity"),
        ("e_wire_coil_cooling", "area_mm2", 0.5, "ampacity"),
        ("e_wire_feed_stop_a", "details.limit_a", 14, "limiter"),
        ("e_wire_feed_stop_a", "details.limit_a", 30, "ampacity"),
        ("e_relay_fuel", "rating_a", 6, "relay rating"),
        ("e_wire_return_lidar", "length_m", 96, "voltage drop"),
        ("e_fuse_wash", "rating_a", 4, "exceeds fuse"),
        ("e_fuse_primary", "rating_a", 50, "ampacity"),
        ("e_battery_a", "details.capacity_a", 94, "power budget"),
        ("e_battery_b", "details.capacity_a", 28, "power budget"),
        ("e_relay_cooling", "details.coil_a", 8.1, "exceeds fuse"),
        ("e_pump", "details.current_a", float("nan"), "positive"),
        ("e_brake_b", "details.rail", "a", "supply channel"),
        ("e_wire_trunk_engine", "details.role", "data", "conflicting pin"),
        ("e_wire_trunk_engine", "b", "e_missing", "invalid"),
        ("e_wire_vision_camera_compute_a_ETH_P", "length_m", 3, "unequal pair"),
        ("e_wire_vision_camera_compute_a_ETH_N", "details.limit_a", 15, "data conductor"),
        ("e_bus_reserve", "protocol", "LIN", "members or protocol"),
        ("e_status_vision_camera", "sender", "e_compute_a", "sender coverage"),
    ],
)
def test_sedan_electrical_faults(
    nodes: list[dict], key: str, field: str, bad: object, error: str
) -> None:
    item = find(nodes, key)
    if field.startswith("details."):
        item = item["details"]
        field = field.split(".")[1]
    item[field] = bad
    with pytest.raises(ValueError, match=error):
        validate(CAR, nodes)


def test_reconnected_but_wrong_return_cannot_pass(nodes: list[dict]) -> None:
    # All pins still have one wire. A cyclic reassignment bypasses the star point.
    ground = find(nodes, "e_wire_ground_primary")
    tail = find(nodes, "e_wire_return_compute_a")
    ground["b"], tail["b"] = tail["b"], ground["b"]
    with pytest.raises(ValueError, match="loop|missing return"):
        validate(CAR, nodes)


@pytest.mark.parametrize(
    ("key", "error"),
    [
        ("e_wire_return_compute_b", "open_reason"),
        ("e_wire_motion_eps_a_brake_a_CAN_L", "open_reason"),
        ("e_signal_reserve_imu", "incomplete telemetry"),
        ("e_plug_speed_fl", "invalid"),
        ("e_fuse_steer_b", "invalid"),
    ],
)
def test_missing_inventory(nodes: list[dict], key: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        validate(CAR, [n for n in nodes if n["id"] != key])


def test_exact_check_never_rewrites(tmp_path: Path, nodes: list[dict]) -> None:
    path = tmp_path / "ref-sedan.json"
    # Even an intentionally unused sealed cavity is part of the declared inventory.
    path.write_bytes(
        encode({"id": CAR["id"], "electrical": [n for n in nodes if "open_reason" not in n]})
    )
    original = path.read_bytes()
    with pytest.raises(ValueError, match="differs"):
        publish(DESIGNS[CAR["id"]], tmp_path, True)
    assert original == path.read_bytes()


def test_physical_mapping_and_short_conductor(nodes: list[dict]) -> None:
    fixture = [
        {"id": key, "kind": "Part", "xyz_m": [0, 0, 0]}
        for key in {node["details"]["part"] for node in nodes if "part" in node.get("details", {})}
    ]
    validate_geometry(nodes, fixture)
    with pytest.raises(ValueError, match="missing mass owner"):
        validate_geometry(nodes, [n for n in fixture if n["id"] != "m_loom"])
    find(fixture, "m_compute_b")["xyz_m"] = [3, 0, 0]
    with pytest.raises(ValueError, match="shorter than endpoint span"):
        validate_geometry(nodes, fixture)
