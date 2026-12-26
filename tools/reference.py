"""Run design-specific checks on the actual JSON records before computing coverage."""

from collections.abc import Callable

from data.reference.electrical.design import DESIGNS as ELECTRICAL_DESIGNS
from data.reference.electrical.generate import build as build_harness
from data.reference.electrical.validate import validate, validate_geometry
from data.reference.mechanical.generate import sedan
from data.reference.mechanical.inspection import SEDAN_COUNTS, inspect_inventory

# Each callable produces a fresh in-memory document. The counts are independent of the builder.
MECHANICAL_DESIGNS: dict[str, tuple[Callable[[], dict], dict[str, tuple[int, int]]]] = {
    "ref-sedan": (sedan, SEDAN_COUNTS),
}


def verify_design_set(present: set[str]) -> None:
    """A missing pair of files cannot be detected by comparing their names alone."""
    for designs in (MECHANICAL_DESIGNS, ELECTRICAL_DESIGNS):
        if differences := present ^ set(designs):
            raise ValueError(
                f"Reference inventory differs from declared designs: {sorted(differences)}"
            )


def match_records(section: str, actual: list[dict], expected: list[dict]) -> None:
    """Check every ID and field while tolerating a different record order or JSON layout."""
    design = {node["id"]: node for node in expected}
    for item in actual:
        key = item["id"]
        template = design.pop(key, None)
        if template is None:
            raise ValueError(f"{section}: unexpected record {key}")
        if item != template:
            changed = sorted(
                k
                for k in item.keys() | template.keys()
                if k not in item or k not in template or item[k] != template[k]
            )
            raise ValueError(f"{section} {key}: differs from design in {', '.join(changed)}")
    if design:
        raise ValueError(f"{section}: missing record {min(design)}")


def validate_design(vehicle: dict, mechanical: list[dict], electrical: list[dict]) -> dict:
    """The caller has already checked types, record IDs, tree reachability and pin links."""
    key = vehicle["id"]
    if key not in MECHANICAL_DESIGNS or key not in ELECTRICAL_DESIGNS:
        raise ValueError(f"Unknown reference design {key}")
    generate, counts = MECHANICAL_DESIGNS[key]
    inspect_inventory({"vehicle": vehicle, "mechanical": mechanical}, counts)
    metrics = validate(vehicle, electrical)
    if not isinstance(metrics, dict):
        raise ValueError("circuit analysis must return a metrics object")
    try:
        validate_geometry(electrical, mechanical)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"Malformed electrical geometry details: {error}") from error
    tree = generate()
    harness = build_harness(ELECTRICAL_DESIGNS[key])
    match_records("vehicle", [vehicle], [tree["vehicle"]])
    match_records("mechanical", mechanical, tree["mechanical"])
    match_records("electrical", electrical, harness["electrical"])
    return metrics
