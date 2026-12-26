"""Reject subtle inventory changes even in a standalone build, outside scripts/check.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.build import document
from tools.validate import ROOT, mechanical_metrics

REFERENCE = ROOT / "data/reference"


@pytest.fixture
def pair() -> tuple[dict, list[dict], list[dict]]:
    tree = json.loads((REFERENCE / "mechanical/ref-sedan.json").read_bytes())
    harness = json.loads((REFERENCE / "electrical/ref-sedan.json").read_bytes())
    return tree["vehicle"], tree["mechanical"], harness["electrical"]


def by_id(records: list[dict], key: str) -> dict:
    return next(node for node in records if node["id"] == key)


def run_build(root: Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-m", "tools.build", "--root", str(root)],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )


def test_cli_rejects_a_missing_pair(tmp_path: Path) -> None:
    (tmp_path / "data/reference").mkdir(parents=True)
    result = run_build(tmp_path)
    assert result.returncode != 0 and b"ref-sedan" in result.stderr
    assert not (tmp_path / "build").exists() and not (tmp_path / "web").exists()


def test_cli_missing_bolt_preserves_existing_outputs(tmp_path: Path, pair: tuple) -> None:
    vehicle, mechanical, electrical = pair
    mechanical.remove(by_id(mechanical, "m_rim_fl_fix_05"))
    assert mechanical_metrics(vehicle, mechanical)["mass_error_pct"] < 5
    for section, data in (
        ("mechanical", {"vehicle": vehicle, "mechanical": mechanical}),
        ("electrical", {"id": vehicle["id"], "electrical": electrical}),
    ):
        path = tmp_path / "data/reference" / section / "ref-sedan.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    outputs = [tmp_path / "build/autotwin.sqlite", tmp_path / "web/public/generated/index.json"]
    for path in outputs:
        path.parent.mkdir(parents=True)
        path.write_bytes(b"previous")
    result = run_build(tmp_path)
    assert result.returncode != 0
    assert b"ref-sedan.json" in result.stderr and b"m_wheels" in result.stderr
    assert b"Traceback" not in result.stderr
    assert all(path.read_bytes() == b"previous" for path in outputs)


def test_record_order_has_no_effect_on_validation(pair: tuple) -> None:
    vehicle, mechanical, electrical = pair
    result = document(vehicle, mechanical[::-1], electrical[::-1])
    assert result["coverage"]["reference"] == 100
    assert result["metrics"]["electrical"]["wire_count"] == 168


def test_unreachable_conductor(pair: tuple) -> None:
    by_id(pair[2], "e_wire_supply_camera")["length_m"] = 0.0001
    with pytest.raises(ValueError, match="shorter than endpoint span"):
        document(*pair)


def test_missing_mass_owner(pair: tuple) -> None:
    by_id(pair[2], "e_wire_supply_camera")["details"]["part"] = "m_nonexistent"
    with pytest.raises(ValueError, match="missing mass owner"):
        document(*pair)


def test_malformed_details_report_value_error(pair: tuple) -> None:
    del by_id(pair[2], "e_plug_speed_fl")["details"]
    with pytest.raises(ValueError, match="details"):
        document(*pair)


def test_extra_unwired_bus(pair: tuple) -> None:
    electrical = pair[2]
    bus = next(node for node in electrical if node["kind"] == "Bus")
    electrical.append({**bus, "id": "e_ghost_bus"})
    with pytest.raises(ValueError, match="e_ghost_bus"):
        document(*pair)


def test_missing_sealed_pin(pair: tuple) -> None:
    electrical = pair[2]
    pin = next(node for node in electrical if "open_reason" in node)
    electrical.remove(pin)
    with pytest.raises(ValueError, match=pin["id"]):
        document(*pair)


def test_torque_drift(pair: tuple) -> None:
    by_id(pair[1], "m_rim_fl_fix_05")["torque_nm"] -= 1
    with pytest.raises(ValueError, match="m_rim_fl_fix_05.*torque_nm"):
        document(*pair)


def test_geometry_drift(pair: tuple) -> None:
    by_id(pair[1], "m_rim_fl_fix_05")["xyz_m"] = [0, 0, 0.5]
    with pytest.raises(ValueError, match="detached"):
        document(*pair)


def test_dynamics_drift(pair: tuple) -> None:
    pair[0]["max_drive_n"] += 20
    with pytest.raises(ValueError, match="max_drive_n"):
        document(*pair)
