"""Reconcile reference equipment with the BOM and report evidence per variant."""

import argparse
import math
from collections import Counter
from pathlib import Path

from tools.build import CONFIDENCES, load_catalog

ROOT = Path(__file__).resolve().parents[1]
# Keep these targets independent of the generators. See docs/reference-design.md.
COMMON = set(
    "body chassis suspension steering brakes wheels transmission driveline cooling low_voltage lighting hvac interior safety adas infotainment".split()
)
DESIGNS = {
    "ref-sedan": ("gasoline", "AT", 1440, {"engine", "fuel", "exhaust"}),
    "ref-suv": ("BEV", "1-speed", 2100, {"motor", "hv_battery", "bms"}),
}
EQUIPMENT = {"ECU", "Sensor", "Actuator", "Splice", "Ground", "Fuse", "Relay"}
PHYSICAL = EQUIPMENT | {"Connector", "Pin", "Wire"}
NETWORKS = {"CAN", "LIN", "Automotive Ethernet"}


def reconcile(doc: dict) -> None:
    """Check design boundaries spanning two independently authored files."""
    vehicle = doc["vehicle"]
    key = vehicle["id"]
    tree = doc["mechanical"]
    circuit = doc["electrical"]
    if key in DESIGNS:
        power, transmission, mass, unique = DESIGNS[key]
        if (vehicle["powertrain"], vehicle["transmission"], vehicle["mass_kg"]) != (
            power,
            transmission,
            mass,
        ):
            raise ValueError(f"{key} disagrees with the design targets")
        systems = {item["id"] for item in tree if item["kind"] == "System"}
        missing = {f"m_{name}" for name in COMMON | unique} - systems
        if missing:
            raise ValueError(f"{key} missing systems {sorted(missing)}")
    parts = {item["id"] for item in tree if item["kind"] == "Part"}
    for device in circuit:
        if device["kind"] in PHYSICAL:
            owner = device.get("details", {}).get("part")
            if owner not in parts:
                raise ValueError(f"{key} {device['id']} has no matching BOM part for {owner}")
    protocols = {item["protocol"] for item in circuit if item["kind"] == "Bus"}
    if NETWORKS - protocols:
        raise ValueError(f"{key} missing networks {sorted(NETWORKS - protocols)}")
    mounted: set[tuple] = set()
    for record in tree:
        if record["kind"] == "Fastener":
            mount = (record["parent"], *record["xyz_m"])
            if mount in mounted or record["quantity"] != 1:
                raise ValueError(f"{key} ambiguous fastener position {mount}")
            mounted.add(mount)
    if doc["unknown"] or any(r["confidence"] != "reference" for r in [vehicle, *tree, *circuit]):
        raise ValueError(f"{key} reference ownership inconsistent")


def audit(catalogue: list[dict]) -> None:
    """Reject broken cross-references and misleading evidence totals."""
    for doc in catalogue:
        variant = doc["vehicle"]
        counts = Counter(
            item["confidence"]
            for item in [variant, *doc["mechanical"], *doc["electrical"], *doc["unknown"]]
        )
        for key in CONFIDENCES:
            fraction = 100 * counts[key] / counts.total()
            if not math.isclose(fraction, doc["coverage"][key], abs_tol=1e-6):
                raise ValueError(f"{variant['id']} incorrect {key} coverage")
        if variant["confidence"] == "reference":
            reconcile(doc)
        elif doc["mechanical"] or doc["electrical"] or not doc["unknown"]:
            raise ValueError(f"{variant['id']} unexpected content in an identity-only profile")


def cell(value: object) -> str:
    if value is None:
        return "—"
    return str(value).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def row(*values: object) -> str:
    return "| " + " | ".join(map(cell, values)) + " |"


def render(catalogue: list[dict]) -> str:
    audit(catalogue)
    lines = [
        "# Catalogue coverage · Độ phủ dữ liệu",
        "",
        "Run `uv run python -m reports.inventory` to refresh this report. "
        "Percentages count one vehicle identity, each declared node and each explicit gap. "
        "An unavailable system or electrical category counts once because the number of missing components is unknown. "
        "More source links never inflate the score. See the [coverage definition](../schema/CONTRACT.md#validation-and-reporting).",
        "",
        "Tỷ lệ tính theo bản ghi và từng nhóm dữ liệu còn thiếu. "
        "100% reference chỉ mô tả nguồn gốc của thiết kế đã khai báo. "
        "Các tỷ lệ này không đo số linh kiện thực tế của xe thương mại.",
        "",
        row(
            "Vehicle ID and evidence",
            "Make",
            "Model",
            "Year",
            "Trim",
            "Market",
            "Gearbox",
            "Verified %",
            "Reference %",
            "Estimated %",
            "Unknown %",
            "Gaps",
        ),
        row(
            "---", "---", "---", "---:", "---", "---", "---", "---:", "---:", "---:", "---:", "---:"
        ),
    ]
    for doc in catalogue:
        v = doc["vehicle"]
        link = f"[{v['id']}](<{v['source_url']}>)"
        lines.append(
            row(
                link,
                v["make"],
                v["model"],
                v["year"],
                v["trim"],
                v["market"],
                v["transmission"],
                *(f"{doc['coverage'][key]:.2f}" for key in CONFIDENCES),
                len(doc["unknown"]),
            )
        )
    lines.extend(
        [
            "",
            "## Reference inventory · Thiết kế tham chiếu",
            "",
            "Counts include individually located fasteners, spare pins with explicit reasons and wires between named connector pins. "
            "Device mass is counted only in mechanical parts. See the [design boundary](../docs/reference-design.md).",
            "",
            row(
                "Design",
                "Systems",
                "Assemblies",
                "Parts",
                "Fasteners",
                "Devices",
                "Connectors",
                "Pins",
                "Wires",
                "Buses",
                "Messages",
                "Signals",
            ),
            row("---", *("---:" for _ in range(11))),
        ]
    )
    refs = [d for d in catalogue if d["vehicle"]["confidence"] == "reference"]
    for doc in refs:
        counts = Counter(
            node["kind"] for section in ("mechanical", "electrical") for node in doc[section]
        )
        lines.append(
            row(
                doc["vehicle"]["id"],
                counts["System"],
                counts["Assembly"],
                counts["Part"],
                counts["Fastener"],
                sum(counts[k] for k in EQUIPMENT),
                *(counts[k] for k in ("Connector", "Pin", "Wire", "Bus", "Message", "Signal")),
            )
        )
    lines.extend(
        [
            "",
            row(
                "Design",
                "Target kg",
                "BOM kg",
                "Error %",
                "Circuits",
                "Wire m",
                "Load W",
                "Available W",
                "Headroom W",
                "Highest drop %",
            ),
            row("---", *("---:" for _ in range(9))),
        ]
    )
    for doc in refs:
        v, metrics = doc["vehicle"], doc["metrics"]
        power = metrics["electrical"]
        lines.append(
            row(
                v["id"],
                v["mass_kg"],
                f"{metrics['bom_mass_kg']:.3f}",
                f"{metrics['mass_error_pct']:.3f}",
                power["circuit_count"],
                *(
                    f"{power[k]:.2f}"
                    for k in (
                        "wire_length_m",
                        "total_power_w",
                        "available_power_w",
                        "headroom_w",
                        "max_voltage_drop_pct",
                    )
                ),
            )
        )
    lines.extend(
        [
            "",
            "Power figures use the stated design load case. Combined capacity does not imply that energy can be shared between independent rails. See the [electrical analysis](../data/reference/electrical/) for the individual circuit assumptions.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on an outdated snapshot")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/coverage.md")
    args = parser.parse_args()
    docs = load_catalog()
    content = render(docs)
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != content:
            raise SystemExit("Refresh the snapshot with uv run python -m reports.inventory")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8", newline="\n")
    print(
        f"Reconciled {len(docs)} vehicles with {sum(len(d['unknown']) for d in docs)} explicit gaps."
    )


if __name__ == "__main__":
    main()
