"""Inventory and geometry checks that follow the project design brief."""

from collections import Counter
from math import isclose

# Independent totals for the released design. Keep these separate from part construction.
# Each tuple contains individual part and fastener counts at one system.
SEDAN_COUNTS = {
    "m_body": (47, 139),
    "m_chassis": (24, 36),
    "m_suspension": (26, 60),
    "m_wheels": (16, 20),
    "m_brakes": (28, 24),
    "m_steering": (7, 15),
    "m_engine": (57, 75),
    "m_transmission": (14, 27),
    "m_driveline": (7, 0),
    "m_fuel": (6, 15),
    "m_exhaust": (5, 14),
    "m_cooling": (7, 13),
    "m_low_voltage": (9, 41),
    "m_lighting": (4, 12),
    "m_hvac": (5, 21),
    "m_interior": (24, 90),
    "m_safety": (10, 34),
    "m_adas": (7, 18),
    "m_infotainment": (3, 12),
}


def inspect_inventory(document: dict, expected: dict[str, tuple[int, int]]) -> None:
    """Inspect a tree after checking its typed parent links and reachability."""
    vehicle = document["vehicle"]
    by_id = {item["id"]: item for item in document["mechanical"]}
    counts: dict[str, Counter[str]] = {
        k: Counter() for k, n in by_id.items() if n["kind"] == "System"
    }
    length = vehicle["length_m"] / 2
    width = vehicle["width_m"] / 2
    bounds = ((-length, length), (-width, width), (0, vehicle["height_m"]))
    hardware: set[tuple[float, ...]] = set()
    for key, item in by_id.items():
        if item["kind"] not in {"Part", "Fastener"}:
            continue
        if item["quantity"] != 1:
            raise ValueError(f"{key} requires an individual mounting position")
        for coord, span, (low, high) in zip(item["xyz_m"], item["size_m"], bounds, strict=True):
            if coord - span / 2 < low - 1e-6 or coord + span / 2 > high + 1e-6:
                raise ValueError(f"{key} extends outside vehicle envelope")
        parent = by_id[item["parent"]]
        if item["kind"] == "Fastener":
            point = tuple(item["xyz_m"])
            if point in hardware:
                raise ValueError(f"{key} duplicates an existing mounting position")
            hardware.add(point)
            if parent["joint"] != "fastener":
                raise ValueError(f"{key} has no matching fastened joint")
            if not any(
                isclose(item["length_mm"], dimension * 1000) for dimension in item["size_m"]
            ):
                raise ValueError(f"{key} hardware length and geometry disagree")
            for a, b, c, d in zip(
                point, parent["xyz_m"], item["size_m"], parent["size_m"], strict=True
            ):
                if abs(a - b) > (c + d) / 2 + 1e-6:
                    raise ValueError(f"{key} detached from parent")
        while parent["kind"] != "System":
            parent = by_id[parent["parent"]]
        counts[parent["id"]][item["kind"]] += 1
    actual = {k: (v["Part"], v["Fastener"]) for k, v in counts.items()}
    if actual != expected:
        differences = sorted(
            k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k)
        )
        raise ValueError(f"inventory differs from manifest at {', '.join(differences)}")
