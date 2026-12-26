"""Check the actual connection graph and calculate DC budgets for the reference harness."""

from collections import Counter
from itertools import pairwise
from math import dist, fsum, isfinite

from tools.validate import check_ids, electrical_links

from .design import DESIGNS, LINES, Branch, Bus, Design

# Design constants, not service data. Area (mm²) -> maximum sustained current (A).
AMPACITY = {0.35: 3, 0.5: 5, 1: 8, 1.5: 12, 2.5: 18, 4: 27, 6: 35}
RESISTIVITY = 0.021  # Ω·mm²/m for the warm conductor in this model
MAX_DROP_PCT = 5.0


def validate_geometry(electrical: list[dict], mechanical: list[dict]) -> None:
    """Every physical record must have mass ownership and every cut must reach both ends."""
    parts = {n["id"]: n for n in mechanical if n["kind"] == "Part"}
    devices = {n["id"]: n for n in electrical}
    for node in electrical:
        if (
            node["kind"] not in {"Signal", "Bus", "Message"}
            and node["details"].get("part") not in parts
        ):
            raise ValueError(f"{node['id']}: missing mass owner")

    def position(pin: str) -> list[float]:
        connector = devices[devices[pin]["connector"]]
        device = devices[connector["device"]]
        part = device["details"]["part"]
        if device["kind"] == "Ground":
            # The star terminals belong to the loom and mount on their respective panels.
            part = "m_distribution_" + device["details"]["rail"]
        return parts[part]["xyz_m"]

    for node in electrical:
        if node["kind"] == "Wire":
            span = dist(position(node["a"]), position(node["b"]))
            if node["length_m"] < span:
                raise ValueError(f"{node['id']}: conductor shorter than endpoint span {span:.3f} m")


def positive(record: dict, field: str) -> float:
    value = record.get(field)
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"Invalid positive {field}")
    return value


class Trace:
    """Resolve every actual pin through its connector and consume each wire exactly once."""

    def __init__(self, records: list[dict]):
        check_ids(records)
        electrical_links(records)
        self.nodes = {n["id"]: n for n in records}
        self.routes: dict[tuple[str, str, str, str], dict] = {}
        self.wires = [n for n in records if n["kind"] == "Wire"]
        self.touched: set[str] = set()
        self.losses: list[float] = []
        pins: set[str] = set()
        for wire in self.wires:
            endpoints = []
            meta = wire["details"]
            for side in ("a", "b"):
                pin = self.nodes[wire[side]]
                if pin["id"] in pins:
                    raise ValueError(f"{wire['id']}: pin used by multiple conductors")
                pins.add(pin["id"])
                if pin["details"].get("port") != side or any(
                    pin["details"].get(k) != meta.get(k) for k in ("role", "circuit", "bus", "line")
                ):
                    raise ValueError(f"{wire['id']}: conflicting pin function or circuit")
                connector = self.nodes[pin["connector"]]
                endpoints.append(connector["device"])
            a, b = endpoints
            route = (meta["circuit"], a, b, meta.get("line", ""))
            if a == b or route in self.routes:
                raise ValueError(f"{wire['id']}: loop or duplicate connection")
            self.routes[route] = wire
            self.touched.update(endpoints)
        for node in records:
            if (
                node["kind"] in {"ECU", "Sensor", "Actuator", "Relay", "Fuse", "Ground", "Splice"}
                and node["id"] not in self.touched
            ):
                raise ValueError(f"{node['id']}: device without physical connection")

    def device(self, key: str, kind: str, rail: str, circuit: str | None = None) -> dict:
        item = self.nodes.get(key)
        if not item or item["kind"] != kind or item["details"].get("rail") != rail:
            raise ValueError(f"{key}: missing or wrong device or supply channel")
        if circuit and item["details"].get("circuit") != circuit:
            raise ValueError(f"{key}: wrong branch")
        return item

    def segment(self, circuit: str, a: str, b: str, role: str, line: str = "") -> dict:
        wire = self.routes.pop((circuit, a, b, line), None)
        if not wire or wire["details"]["role"] != role:
            raise ValueError(f"{circuit}: missing {role} connection {a} to {b} {line}")
        return wire

    def drop(self, circuit: str, a: str, b: str, role: str, current: float, fuse: float) -> float:
        wire = self.segment(circuit, a, b, role)
        limit = fuse
        if role == "feed":
            # An inline downstream fuse cannot protect an upstream short.
            limit = positive(wire["details"], "limit_a")
            if limit < current:
                raise ValueError(f"{circuit}: source current limiter undersized")
        area = positive(wire, "area_mm2")
        if max(fuse, limit) > AMPACITY.get(area, 0):
            raise ValueError(f"{wire['id']}: protection exceeds wire ampacity")
        volts = RESISTIVITY * positive(wire, "length_m") / area * current
        self.losses.append(volts * current)
        return volts

    def network(self, spec: Bus) -> None:
        bus_id = "e_bus_" + spec.key
        bus = self.nodes[bus_id]
        members = ["e_" + name for name in spec.members]
        if bus["kind"] != "Bus" or bus["protocol"] != spec.protocol or bus["members"] != members:
            raise ValueError(f"{bus_id}: wrong members or protocol")
        if len({self.nodes[key]["details"]["rail"] for key in members}) != 1:
            raise ValueError(f"{bus_id}: primary and reserve channels bridged")
        lines = LINES[spec.protocol]
        if bus["details"]["lines"] != list(lines) or bus["details"]["endpoints"] != [
            members[0],
            members[-1],
        ]:
            raise ValueError(f"{bus_id}: wrong physical lines or endpoints")
        if spec.protocol == "Automotive Ethernet" and len(members) != 2:
            raise ValueError("Ethernet link requires two endpoints")
        for a, b in pairwise(members):
            lengths = set()
            for line in lines:
                wire = self.segment(bus_id, a, b, "data", line)
                if wire["details"]["bus"] != bus_id or positive(
                    wire["details"], "limit_a"
                ) > AMPACITY.get(positive(wire, "area_mm2"), 0):
                    raise ValueError(f"{bus_id}: invalid data conductor or current limit")
                lengths.add(positive(wire, "length_m"))
            if len(lengths) != 1:
                raise ValueError(f"{bus_id}: unequal pair lengths")
        messages = [n for n in self.nodes.values() if n["kind"] == "Message" and n["bus"] == bus_id]
        if Counter(n["sender"] for n in messages) != Counter(members):
            raise ValueError(f"{bus_id}: incomplete sender coverage")
        signals = Counter(n["message"] for n in self.nodes.values() if n["kind"] == "Signal")
        if any(signals[n["id"]] != 1 for n in messages):
            raise ValueError(f"{bus_id}: incomplete telemetry")

    def branch(self, spec: Branch) -> dict:
        key, rail = spec.key, spec.rail
        source = "e_battery_" + rail
        circuit = "e_fuse_" + key
        joint = "e_split_" + key
        ground = "e_ground_" + key
        relay = "e_relay_" + key if spec.relay_a else None
        voltage = positive(self.device(source, "ECU", rail)["details"], "voltage_v")
        fuse = positive(self.device(circuit, "Fuse", rail, circuit), "rating_a")
        self.device(joint, "Splice", rail, circuit)
        self.device(ground, "Ground", rail, circuit)
        loads: dict[str, float] = {}
        for load in spec.loads:
            target = "e_" + load.key
            item = self.device(target, load.kind, rail, circuit)
            loads[target] = positive(item["details"], "current_a")
        coil = 0.0
        if relay:
            contact = self.device(relay, "Relay", rail, circuit)
            if positive(contact, "rating_a") < fuse:
                raise ValueError(f"{relay}: relay rating below fuse")
            coil = positive(contact["details"], "coil_a")
        payload = fsum(loads.values())
        current = payload + coil
        if current > fuse:
            raise ValueError(f"{circuit}: simultaneous demand exceeds fuse")
        shared = self.drop(circuit, source, circuit, "feed", current, fuse)
        shared += self.drop(circuit, ground, source, "return", current, fuse)
        drops = {}
        if relay:
            shared += self.drop(circuit, circuit, relay, "supply", current, fuse)
            drops[relay] = shared + self.drop(circuit, relay, ground, "return", coil, fuse)
        shared += self.drop(circuit, relay or circuit, joint, "supply", payload, fuse)
        for target, amps in loads.items():
            outgoing = self.drop(circuit, joint, target, "supply", amps, fuse)
            returning = self.drop(circuit, target, ground, "return", amps, fuse)
            drops[target] = shared + outgoing + returning
        worst = max(drops.values())
        pct = 100 * worst / voltage
        if pct > MAX_DROP_PCT:
            raise ValueError(f"{circuit}: voltage drop {pct:.2f}% exceeds {MAX_DROP_PCT}%")
        return {
            "id": circuit,
            "source": source,
            "fuse": circuit,
            "relay": relay,
            "loads": list(loads),
            "current_a": round(current, 6),
            "fuse_a": fuse,
            "drop_v": round(worst, 6),
            "drop_pct": round(pct, 6),
            "terminal_v": {k: round(voltage - v, 6) for k, v in drops.items()},
        }

    def solve(self, design: Design) -> dict:
        circuits = [self.branch(b) for b in design.branches]
        for network in design.networks:
            self.network(network)
        if self.routes:
            raise ValueError(f"Unexpected conductor {next(iter(self.routes))}")
        channels: list[dict] = []
        for supply in design.supplies:
            source = "e_battery_" + supply.rail
            info = self.nodes[source]["details"]
            if info.get("role") != "source":
                raise ValueError(f"{source}: wrong source type")
            capacity = positive(info, "capacity_a")
            voltage = positive(info, "voltage_v")
            current = fsum(c["current_a"] for c in circuits if c["source"] == source)
            if current > capacity:
                raise ValueError(f"{source}: power budget exceeded")
            channels.append(
                {
                    "source": source,
                    "voltage_v": voltage,
                    "capacity_a": capacity,
                    "current_a": round(current, 6),
                    "power_w": round(voltage * current, 6),
                    "available_w": round(voltage * capacity, 6),
                    "headroom_w": round(voltage * (capacity - current), 6),
                }
            )
        total = fsum(c["power_w"] for c in channels)
        available = fsum(c["available_w"] for c in channels)
        return {
            "total_current_a": round(fsum(c["current_a"] for c in channels), 6),
            "total_power_w": round(total, 6),
            "available_power_w": round(available, 6),
            "headroom_w": round(available - total, 6),
            "wire_loss_w": round(fsum(self.losses), 6),
            "max_voltage_drop_v": max(c["drop_v"] for c in circuits),
            "max_voltage_drop_pct": max(c["drop_pct"] for c in circuits),
            "wire_length_m": round(fsum(w["length_m"] for w in self.wires), 6),
            "wire_count": len(self.wires),
            "circuit_count": len(circuits),
            "channel_count": len(channels),
            "channels": channels,
            "circuits": circuits,
        }


def validate(vehicle: dict, electrical: list[dict]) -> dict:
    """Validate in-memory records without network access or changes to the source."""
    try:
        return Trace(electrical).solve(DESIGNS[vehicle["id"]])
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        raise ValueError(f"Invalid reference electrical inventory: {exc}") from exc
