"""A small mechanical BOM builder. Coordinates are absolute, metres, x forward and y left."""

from dataclasses import dataclass
from math import cos, pi, sin

SOURCE = {
    "source_url": "https://github.com/shirmtry/autotwin-l5/tree/main/data/reference/mechanical",
    "retrieved_at": "2026-12-26",
    "license": "Apache-2.0",
    "confidence": "reference",
}
Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Hardware:
    name: str
    name_vi: str
    width_mm: float
    length_mm: float
    mass_g: float
    thread: str | None = None
    grade: str | None = None
    torque_nm: float | None = None


# Design values for the digital model. These are not service instructions.
CLIP = Hardware("Panel clip", "Kẹp ốp", 13, 18, 3)
SCREW = Hardware("Machine screw", "Vít máy", 8, 14, 3, "M4x0.7", "8.8", 2.4)
SMALL = Hardware("Flange bolt", "Bu lông bích", 11, 20, 8, "M6x1", "8.8", 9)
BOLT = Hardware("Flange bolt", "Bu lông bích", 15, 30, 19, "M8x1.25", "8.8", 22)
FRAME = Hardware("Frame bolt", "Bu lông khung", 19, 45, 41, "M10x1.5", "10.9", 56)
PIVOT = Hardware("Pivot bolt", "Bu lông trục", 22, 65, 74, "M12x1.5", "10.9", 90)
LUG = Hardware("Wheel bolt", "Bu lông bánh xe", 23, 31, 52, "M12x1.5", "10.9", 105)
NUT = Hardware("Flange nut", "Đai ốc bích", 15, 9, 8, "M8x1.25", "8", 20)


@dataclass(frozen=True)
class Mount:
    """Rectangular or circular bolt pattern on a specified face of the part envelope."""

    hardware: Hardware
    count: int
    face: str = "+z"
    radius: float | None = None

    def positions(self, centre: Vector, size: Vector) -> list[list[float]]:
        if self.count < 1:
            raise ValueError("empty mounting pattern")
        axis = "xyz".index(self.face[1])
        u, v = sorted((i for i in range(3) if i != axis), key=lambda i: -size[i])
        origin = list(centre)
        direction = 1 if self.face[0] == "+" else -1
        origin[axis] += direction * (size[axis] - self.hardware.length_mm / 1000) / 2
        if self.radius is not None:
            angles = [i * 2 * pi / self.count for i in range(self.count)]
            offsets = [(self.radius * cos(a), self.radius * sin(a)) for a in angles]
        elif self.count <= 2:
            offsets = [((i * 2 + 1 - self.count) * size[u] * 0.38, 0.0) for i in range(self.count)]
        else:
            offsets = []
            for sign, amount in ((1, (self.count + 1) // 2), (-1, self.count // 2)):
                for i in range(amount):
                    t = 2 * i / (amount - 1) - 1 if amount > 1 else 0
                    offsets.append((t * 0.39 * size[u], sign * 0.35 * size[v]))
        positions = []
        for du, dv in offsets:
            pos = origin.copy()
            pos[u] += du
            pos[v] += dv
            positions.append([round(x, 6) for x in pos])
        return positions

    def records(self, parent: str, centre: Vector, size: Vector) -> list[dict]:
        stock = self.hardware
        dimensions = [stock.width_mm / 1000] * 3
        dimensions["xyz".index(self.face[1])] = stock.length_mm / 1000
        records = []
        for i, point in enumerate(self.positions(centre, size), 1):
            records.append(
                {
                    **SOURCE,
                    "kind": "Fastener",
                    "id": f"{parent}_fix_{i:02d}",
                    "parent": parent,
                    "name": f"{stock.name} {stock.thread or ''} · {i}/{self.count}".replace(
                        "  ", " "
                    ),
                    "name_vi": f"{stock.name_vi} {stock.thread or ''} · {i}/{self.count}".replace(
                        "  ", " "
                    ),
                    "xyz_m": point,
                    "size_m": dimensions,
                    "mass_kg": stock.mass_g / 1000,
                    "quantity": 1,
                    "joint": "threaded engagement" if stock.thread else "snap fit",
                    "material": "plated steel" if stock.thread else "polyamide",
                    "type": stock.name,
                    "thread": stock.thread,
                    "grade": stock.grade,
                    "length_mm": stock.length_mm,
                    "torque_nm": stock.torque_nm,
                }
            )
        return records


@dataclass(frozen=True)
class Assembly:
    records: list[dict]
    key: str

    def part(
        self,
        key: str,
        name: str,
        vi: str,
        material: str,
        mass: float,
        centre: Vector,
        size: Vector,
        joint: str | Mount,
    ) -> None:
        identifier = "m_" + key
        self.records.append(
            {
                **SOURCE,
                "kind": "Part",
                "id": identifier,
                "parent": self.key,
                "name": name,
                "name_vi": vi,
                "material": material,
                "quantity": 1,
                "mass_kg": mass,
                "xyz_m": [round(x, 6) for x in centre],
                "size_m": [round(x, 6) for x in size],
                "joint": "fastener" if isinstance(joint, Mount) else joint,
            }
        )
        if isinstance(joint, Mount):
            self.records.extend(joint.records(identifier, centre, size))


@dataclass(frozen=True)
class System:
    records: list[dict]
    key: str

    def assembly(self, key: str, name: str, vi: str, centre: Vector, joint: str) -> Assembly:
        identifier = "m_" + key
        self.records.append(
            {
                **SOURCE,
                "kind": "Assembly",
                "id": identifier,
                "parent": self.key,
                "name": name,
                "name_vi": vi,
                "xyz_m": list(centre),
                "joint": joint,
            }
        )
        return Assembly(self.records, identifier)


class Inventory:
    def __init__(self, vehicle: dict):
        self.vehicle = vehicle
        self.records: list[dict] = []

    def system(self, key: str, name: str, vi: str, centre: Vector, joint: str) -> System:
        identifier = "m_" + key
        self.records.append(
            {
                **SOURCE,
                "kind": "System",
                "id": identifier,
                "parent": self.vehicle["id"],
                "name": name,
                "name_vi": vi,
                "xyz_m": list(centre),
                "joint": joint,
            }
        )
        return System(self.records, identifier)

    def document(self) -> dict:
        return {"vehicle": self.vehicle, "mechanical": self.records}
