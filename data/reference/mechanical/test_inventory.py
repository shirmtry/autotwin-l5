"""Independent inventory, placement, negative fixtures and publication checks."""

import math
from collections import Counter
from pathlib import Path

import pytest

from tools.validate import mechanical_metrics

from .generate import HERE, encode, publish, sedan
from .inspection import SEDAN_COUNTS, inspect_inventory


def test_design_labels_inventory_and_mass() -> None:
    document = sedan()
    vehicle, nodes = document["vehicle"], document["mechanical"]
    assert vehicle["mass_kg"] == 1440
    assert vehicle["transmission"] == "AT" and vehicle["powertrain"] == "gasoline"
    assert Counter(n["kind"] for n in nodes) == {
        "System": 19,
        "Assembly": 59,
        "Part": 306,
        "Fastener": 666,
    }
    assert all(n["confidence"] == "reference" for n in [vehicle, *nodes])
    assert all(n["id"].startswith("m_") for n in nodes)
    assert len({n["id"] for n in nodes}) == len(nodes)
    assert mechanical_metrics(vehicle, nodes)["bom_mass_kg"] == 1400.748
    assert (HERE / "ref-sedan.json").read_bytes() == encode(document)
    inspect_inventory(document, SEDAN_COUNTS)


def test_wheelbase_ground_and_bolt_patterns() -> None:
    document = sedan()
    vehicle = document["vehicle"]
    by_id = {n["id"]: n for n in document["mechanical"]}
    for corner in ("fl", "fr", "rl", "rr"):
        tyre = by_id[f"m_tyre_{corner}"]
        rim = by_id[f"m_rim_{corner}"]
        assert tyre["xyz_m"] == rim["xyz_m"]
        x, y, z = tyre["xyz_m"]
        assert abs(x) * 2 == vehicle["wheelbase_m"]
        assert (x > 0) == corner.startswith("f")
        assert (y > 0) == corner.endswith("l")
        assert tyre["size_m"][2] == z * 2
        lugs = [n for n in by_id.values() if n["parent"] == rim["id"]]
        assert len(lugs) == 5
        for lug in lugs:
            a, b, c = lug["xyz_m"]
            assert abs(b) > abs(y)
            assert math.hypot(a - x, c - z) == pytest.approx(0.057, abs=1e-6)
            assert lug["type"] == "Wheel bolt" and lug["thread"] == "M12x1.5"


def test_small_omission_rejected_despite_mass_tolerance() -> None:
    document = sedan()
    nodes = document["mechanical"]
    nodes.remove(next(item for item in nodes if item["id"] == "m_rim_fl_fix_05"))
    assert mechanical_metrics(document["vehicle"], nodes)["mass_error_pct"] < 5
    with pytest.raises(ValueError, match="m_wheels"):
        inspect_inventory(document, SEDAN_COUNTS)


@pytest.mark.parametrize(
    "change, message",
    [
        ({"xyz_m": [0, 0, 0.5]}, "detached"),
        ({"length_mm": 70}, "hardware length"),
        ({"xyz_m": [0, 0, -0.2]}, "outside"),
        ({"quantity": 2}, "individual"),
    ],
)
def test_bad_mount(change: dict, message: str) -> None:
    document = sedan()
    bolt = next(n for n in document["mechanical"] if n["id"] == "m_rim_fr_fix_01")
    bolt.update(change)
    with pytest.raises(ValueError, match=message):
        inspect_inventory(document, SEDAN_COUNTS)


def test_duplicate_position() -> None:
    document = sedan()
    bolts = [n for n in document["mechanical"] if n["parent"] == "m_rim_rl"]
    bolts[0]["xyz_m"] = bolts[1]["xyz_m"]
    with pytest.raises(ValueError, match="duplicates"):
        inspect_inventory(document, SEDAN_COUNTS)


def test_check_does_not_repair_drift(tmp_path: Path) -> None:
    output = tmp_path / "ref-sedan.json"
    raw = encode(sedan()).replace(b'"torque_nm":105', b'"torque_nm":104', 1)
    output.write_bytes(raw)
    with pytest.raises(ValueError, match="differs from design"):
        publish(tmp_path, sedan(), verify=True)
    assert output.read_bytes() == raw
