"""Generate fixed cut lists and explicit device, pin, wire and network records."""

import argparse
import json
from collections import Counter
from itertools import pairwise
from pathlib import Path

from tools.validate import check

from .design import DESIGNS, LINES, Branch, Bus, Design, Supply
from .validate import validate, validate_geometry

ROOT = Path(__file__).parent
SOURCE = {
    "source_url": "https://github.com/shirmtry/autotwin-l5/tree/main/data/reference/electrical",
    "license": "Apache-2.0",
    "retrieved_at": "2026-12-26",
    "confidence": "reference",
}
LABELS = {
    "feed": ("Pack feed", "Cấp từ ắc quy"),
    "supply": ("Supply", "Nguồn"),
    "return": ("Return", "Đường hồi"),
    "data": ("Data", "Dữ liệu"),
}


class Loom:
    def __init__(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.pins: Counter[str] = Counter()
        self.signals: dict[str, tuple[str, str, str]] = {}

    def add(self, kind: str, key: str, name: str, vi: str, **values: object) -> str:
        if key in self.nodes:
            raise ValueError(f"Duplicate electrical record {key}")
        self.nodes[key] = {**SOURCE, "id": key, "kind": kind, "name": name, "name_vi": vi, **values}
        return key

    def device(
        self, kind: str, key: str, name: str, vi: str, details: dict, **values: object
    ) -> None:
        self.add(kind, key, name, vi, details=details, **values)
        self.add(
            "Connector",
            "e_plug_" + key[2:],
            f"{name} plug",
            f"Giắc {vi}",
            device=key,
            details={"part": "m_loom"},
        )

    def pin(self, device: str, details: dict, **extra: object) -> str:
        self.pins[device] += 1
        number = str(self.pins[device])
        target = self.nodes[device]
        suffix = details.get("line", LABELS[details["role"]][0])
        suffix_vi = details.get("line", LABELS[details["role"]][1])
        return self.add(
            "Pin",
            f"e_pin_{device[2:]}_{number}",
            f"{target['name']} · {number} · {suffix}",
            f"{target['name_vi']} · {number} · {suffix_vi}",
            connector="e_plug_" + device[2:],
            number=number,
            details={**details, "part": "m_loom"},
            **extra,
        )

    def wire(
        self,
        key: str,
        circuit: str,
        role: str,
        a: str,
        b: str,
        length: float,
        area: float,
        color: str,
        **extra: object,
    ) -> None:
        details = {"circuit": circuit, "role": role, **extra}
        left = self.pin(a, {**details, "port": "a"})
        right = self.pin(b, {**details, "port": "b"})
        title = extra.get("line", LABELS[role][0])
        vi = extra.get("line", LABELS[role][1])
        self.add(
            "Wire",
            "e_wire_" + key,
            f"{title} · {self.nodes[a]['name']} → {self.nodes[b]['name']}",
            f"{vi} · {self.nodes[a]['name_vi']} → {self.nodes[b]['name_vi']}",
            a=left,
            b=right,
            area_mm2=area,
            color=color,
            length_m=length,
            details={**details, "part": "m_loom"},
        )

    def branch(self, branch: Branch, supply: Supply) -> None:
        key = branch.key
        source = "e_battery_" + branch.rail
        circuit = "e_fuse_" + key
        joint = "e_split_" + key
        ground = "e_ground_" + key
        panel = {"circuit": circuit, "rail": branch.rail, "part": "m_distribution_" + branch.rail}
        self.device(
            "Fuse",
            circuit,
            f"{branch.name} fuse",
            f"Cầu chì {branch.vi}",
            panel,
            rating_a=branch.fuse_a,
        )
        self.device("Splice", joint, f"{branch.name} junction", f"Điểm nối {branch.vi}", panel)
        self.device(
            "Ground",
            ground,
            f"{branch.name} return star",
            f"Điểm mát {branch.vi}",
            {**panel, "part": "m_loom"},
        )
        self.wire(
            "feed_" + key,
            circuit,
            "feed",
            source,
            circuit,
            supply.feeder_m,
            branch.area_mm2,
            "red",
            limit_a=branch.fuse_a,
        )
        previous = circuit
        if branch.relay_a:
            relay = "e_relay_" + key
            self.device(
                "Relay",
                relay,
                f"{branch.name} relay",
                f"Rơ le {branch.vi}",
                {**panel, "coil_a": 0.10},
                rating_a=branch.relay_a,
            )
            self.signals[relay] = ("Contact state", "Trạng thái tiếp điểm", "state")
            self.wire(
                "contact_" + key, circuit, "supply", circuit, relay, 0.12, branch.area_mm2, "orange"
            )
            self.wire(
                "coil_" + key, circuit, "return", relay, ground, 0.17, branch.area_mm2, "black"
            )
            previous = relay
        self.wire(
            "trunk_" + key, circuit, "supply", previous, joint, 0.15, branch.area_mm2, "orange"
        )
        for load in branch.loads:
            target = "e_" + load.key
            self.device(
                load.kind,
                target,
                load.name,
                load.vi,
                {
                    "circuit": circuit,
                    "rail": branch.rail,
                    "part": "m_" + load.key,
                    "current_a": load.current_a,
                },
            )
            self.signals[target] = (load.signal, load.signal_vi, load.unit)
            self.wire(
                "supply_" + load.key,
                circuit,
                "supply",
                joint,
                target,
                load.route_m,
                branch.area_mm2,
                "red",
            )
            self.wire(
                "return_" + load.key,
                circuit,
                "return",
                target,
                ground,
                load.route_m,
                branch.area_mm2,
                "black",
            )
        self.wire(
            "ground_" + key,
            circuit,
            "return",
            ground,
            source,
            supply.feeder_m,
            branch.area_mm2,
            "black",
        )

    def network(self, network: Bus) -> None:
        key = network.key
        bus = "e_bus_" + key
        members = ["e_" + member for member in network.members]
        self.add(
            "Bus",
            bus,
            f"{network.protocol} · {network.name}",
            f"{network.protocol} · {network.vi}",
            protocol=network.protocol,
            members=members,
            details={
                "lines": list(LINES[network.protocol]),
                "endpoints": [members[0], members[-1]],
            },
        )
        for (a, b), length in zip(pairwise(members), network.lengths_m, strict=True):
            for line, color in LINES[network.protocol].items():
                self.wire(
                    f"{key}_{a[2:]}_{b[2:]}_{line}",
                    bus,
                    "data",
                    a,
                    b,
                    length,
                    0.35,
                    color,
                    bus=bus,
                    line=line,
                    limit_a=0.1,
                )
        for sender in members:
            unit = self.nodes[sender]
            signal, vi, symbol = self.signals[sender]
            suffix = f"{key}_{sender[2:]}"
            message = self.add(
                "Message",
                "e_status_" + suffix,
                f"{unit['name']} status · {network.name}",
                f"Trạng thái {unit['name_vi']} · {network.vi}",
                bus=bus,
                sender=sender,
            )
            self.add(
                "Signal",
                "e_signal_" + suffix,
                f"{signal} · {unit['name']}",
                f"{vi} · {unit['name_vi']}",
                message=message,
                unit=symbol,
            )


def build(design: Design) -> dict:
    loom = Loom()
    supplies = {s.rail: s for s in design.supplies}
    for supply in design.supplies:
        key = "battery_" + supply.rail
        loom.device(
            "ECU",
            "e_" + key,
            supply.name,
            supply.vi,
            {
                "role": "source",
                "rail": supply.rail,
                "part": "m_" + key,
                "voltage_v": supply.voltage_v,
                "capacity_a": supply.capacity_a,
            },
        )
    for branch in design.branches:
        loom.branch(branch, supplies[branch.rail])
    for network in design.networks:
        loom.network(network)
    loom.pin(
        "e_bcm",
        {"role": "data", "line": "NC"},
        open_reason="Reserved sealed cavity / Khoang dự phòng có nút bịt",
    )
    return {"id": design.vehicle, "electrical": list(loom.nodes.values())}


def encode(doc: dict) -> bytes:
    # Keep each individual connection on its own line for local comparisons in Git.
    lines = ",\n".join(
        "    " + json.dumps(item, ensure_ascii=False, allow_nan=False) for item in doc["electrical"]
    )
    return (
        '{\n  "id": ' + json.dumps(doc["id"]) + ',\n  "electrical": [\n' + lines + "\n  ]\n}\n"
    ).encode("utf-8")


def publish(design: Design, folder: Path, verify: bool) -> None:
    doc = build(design)
    nodes = doc["electrical"]
    check(doc, "Electrical")
    validate({"id": design.vehicle}, nodes)
    body = ROOT.parent / "mechanical" / (design.vehicle + ".json")
    if body.is_file():
        validate_geometry(nodes, json.loads(body.read_bytes())["mechanical"])
    content = encode(doc)
    path = folder / (design.vehicle + ".json")
    if verify:
        if not path.is_file() or path.read_bytes() != content:
            raise ValueError(
                f"{path}: generated harness differs from design, run python -m data.reference.electrical.generate"
            )
    else:
        path.write_bytes(content)
    print(
        f"{design.vehicle}: {len(nodes)} electrical records, {sum(n['kind'] == 'Wire' for n in nodes)} wires"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify exact output without writing")
    args = parser.parse_args()
    if args.check and {p.stem for p in ROOT.glob("*.json")} != set(DESIGNS):
        raise ValueError("Electrical inventory differs from declared vehicles")
    for design in DESIGNS.values():
        publish(design, ROOT, args.check)


if __name__ == "__main__":
    main()
