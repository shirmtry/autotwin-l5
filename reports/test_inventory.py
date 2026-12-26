"""Test the combined inventory independently of the individual record checks."""

import pytest

from reports.inventory import COMMON, DESIGNS, NETWORKS, PHYSICAL, audit, reconcile, render
from tools.build import document
from tools.test_catalog import OEM


def sample() -> dict:
    vehicle: dict = {
        "id": "ref-sedan",
        "powertrain": "gasoline",
        "transmission": "AT",
        "mass_kg": 1440,
    }
    mechanical: list[dict] = [
        {"kind": "System", "id": "m_" + name} for name in sorted(COMMON | DESIGNS["ref-sedan"][3])
    ]
    mechanical.extend(
        [
            {"kind": "Part", "id": "m_loom"},
            {"kind": "Fastener", "parent": "m_loom", "quantity": 1, "xyz_m": [1, 2, 3]},
        ]
    )
    electrical: list[dict] = [{"kind": "Bus", "protocol": p} for p in sorted(NETWORKS)]
    electrical.extend(
        {"id": name, "kind": name, "details": {"part": "m_loom"}} for name in sorted(PHYSICAL)
    )
    for item in [vehicle, *mechanical, *electrical]:
        item["confidence"] = "reference"
    return {"vehicle": vehicle, "mechanical": mechanical, "electrical": electrical, "unknown": []}


@pytest.mark.parametrize("kind", sorted(PHYSICAL))
def test_all_physical_nodes_need_bom_owner(kind):
    doc = sample()
    reconcile(doc)
    component = next(item for item in doc["electrical"] if item["kind"] == kind)
    component["details"]["part"] = "m_brakes"
    with pytest.raises(ValueError, match="matching BOM part"):
        reconcile(doc)


def test_targets_and_missing_design_items():
    doc = sample()
    doc["vehicle"]["mass_kg"] += 1
    with pytest.raises(ValueError, match="design targets"):
        reconcile(doc)
    doc = sample()
    doc["mechanical"].pop(0)
    with pytest.raises(ValueError, match="missing systems"):
        reconcile(doc)
    doc = sample()
    doc["electrical"].pop(0)
    with pytest.raises(ValueError, match="missing networks"):
        reconcile(doc)
    doc = sample()
    doc["mechanical"].append(doc["mechanical"][-1].copy())
    with pytest.raises(ValueError, match="ambiguous fastener"):
        reconcile(doc)


def test_coverage_is_recomputed_from_source_counts():
    doc = document(OEM, [], [])
    report = render([doc])
    assert "[unit-test](<https://example.org>)" in report
    assert f"{doc['coverage']['unknown']:.2f}" in report
    doc["coverage"]["verified"] += 1
    with pytest.raises(ValueError, match="incorrect verified"):
        audit([doc])
