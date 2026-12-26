"""Build or check the original Aster S assembly inventory."""

import argparse
import json
from collections import Counter
from pathlib import Path

from tools.validate import check, check_ids, mechanical_metrics

from .cabin import cabin, climate, information, low_voltage, restraint
from .combustion import automatic, cooling, engine, fuel_exhaust
from .inspection import SEDAN_COUNTS, inspect_inventory
from .inventory import SOURCE, Inventory
from .running_gear import front_drive, steering, wheel_stations
from .structure import chassis, shell

HERE = Path(__file__).resolve().parent
SEDAN = {
    **SOURCE,
    "id": "ref-sedan",
    "make": "AutoTwin",
    "model": "Aster S",
    "year": 2026,
    "trim": "1.8 6AT",
    "market": "Virtual",
    "engine": "1.8 L I4",
    "transmission": "AT",
    "body": "sedan",
    "powertrain": "gasoline",
    "mass_kg": 1440,
    "length_m": 4.58,
    "width_m": 1.80,
    "height_m": 1.46,
    "wheelbase_m": 2.7,
    "max_drive_n": 4900,
    "max_brake_n": 12300,
    "max_steer_rad": 0.54,
    "notes": "Original six-speed front-drive sedan for simulation only. Includes 45 L gasoline.",
}


def sedan() -> dict:
    design = Inventory(SEDAN.copy())
    shell(design)
    chassis(design)
    wheel_stations(design)
    steering(design)
    engine(design)
    automatic(design)
    front_drive(design)
    fuel_exhaust(design)
    cooling(design)
    low_voltage(design)
    climate(design)
    cabin(design)
    restraint(design)
    information(design)
    return design.document()


def encode(document: dict) -> bytes:
    # One record per line keeps diffs local to the changed part and its mountings.
    def line(record: dict) -> str:
        return json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    nodes = ",\n    ".join(map(line, document["mechanical"]))
    return (
        '{\n  "vehicle": '
        + line(document["vehicle"])
        + ',\n  "mechanical": [\n    '
        + nodes
        + "\n  ]\n}\n"
    ).encode("utf-8")


def publish(folder: Path, document: dict, *, verify: bool) -> None:
    vehicle, nodes = document["vehicle"], document["mechanical"]
    check(document, "Mechanical")
    check_ids([vehicle, *nodes])
    metrics = mechanical_metrics(vehicle, nodes)
    inspect_inventory(document, SEDAN_COUNTS)
    output = folder / (vehicle["id"] + ".json")
    rendered = encode(document)
    if verify:
        if not output.is_file() or output.read_bytes() != rendered:
            raise ValueError(
                f"{output.name} differs from design. Run python -m {__package__}.generate"
            )
    else:
        output.write_bytes(rendered)
    counts = Counter(node["kind"] for node in nodes)
    print(f"{output.name} {dict(counts)} {metrics}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify committed data without writing"
    )
    args = parser.parse_args()
    try:
        if args.check and {p.stem for p in HERE.glob("*.json")} != {SEDAN["id"]}:
            raise ValueError("Mechanical JSON files differ from declared vehicle list")
        publish(HERE, sedan(), verify=args.check)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
