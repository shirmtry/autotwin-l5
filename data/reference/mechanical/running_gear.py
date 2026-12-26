"""Wheel stations, brakes, steering and front drive."""

from .inventory import BOLT, FRAME, LUG, NUT, PIVOT, SMALL, Inventory, Mount
from .structure import ENDS, SIDES


def wheel_stations(bom: Inventory) -> None:
    wheels = bom.system(
        "wheels", "Wheels and tyres", "Bánh xe và lốp", (0, 0, 0.32), "hub pilot seating"
    )
    suspension = bom.system(
        "suspension", "Suspension", "Hệ thống treo", (0, 0, 0.372), "articulated subframe pivots"
    )
    brakes = bom.system(
        "brakes",
        "Service and emergency braking",
        "Phanh chính và dự phòng",
        (0, 0, 0.357),
        "hydraulic brake circuit",
    )
    for end, position, loc, x in ENDS:
        axle_x = x * 1.35
        bar = suspension.assembly(
            f"roll_{end}",
            f"{position.title()} stabilizer",
            f"Thanh cân bằng {loc}",
            (axle_x, 0, 0.292),
            "elastomer bushings",
        )
        bar.part(
            f"anti_roll_{end}",
            f"{position.title()} anti-roll bar",
            f"Thanh chống lắc {loc}",
            "spring steel",
            4.32,
            (axle_x - 0.19, 0, 0.291),
            (0.059, 1.302, 0.032),
            Mount(FRAME, 4, "-z"),
        )
        for side, label, vn, y in SIDES:
            face = "+y" if y > 0 else "-y"
            inner = "-y" if y > 0 else "+y"
            wheel = end + side
            key = f"{position.title()} {label}"
            vi = f"{loc} {vn}"
            centre = (axle_x, y * 0.78, 0.32)
            ring = wheels.assembly(
                f"wheel_{wheel}", f"{key} wheel", f"Bánh {vi}", centre, "concentric hub pilot"
            )
            ring.part(
                f"tyre_{wheel}",
                f"{key} radial tyre",
                f"Lốp hướng kính {vi}",
                "rubber and steel cord",
                10.14,
                centre,
                (0.64, 0.21, 0.64),
                "air-seated bead",
            )
            ring.part(
                f"rim_{wheel}",
                f"{key} alloy rim",
                f"Vành hợp kim {vi}",
                "aluminium",
                10.61,
                centre,
                (0.432, 0.182, 0.432),
                Mount(LUG, 5, face, 0.057),
            )
            ring.part(
                f"valve_{wheel}",
                f"{key} inflation valve",
                f"Van bơm {vi}",
                "brass and EPDM",
                0.026,
                (axle_x + 0.19, y * 0.867, 0.32),
                (0.012, 0.027, 0.012),
                "rubber interference fit",
            )
            ring.part(
                f"cap_{wheel}",
                f"{key} centre cap",
                f"Nắp tâm {vi}",
                "ABS",
                0.063,
                (axle_x, y * 0.883, 0.32),
                (0.069, 0.012, 0.069),
                "integral snap tabs",
            )
            arm = suspension.assembly(
                f"upright_{wheel}",
                f"{key} suspension corner",
                f"Cụm treo {vi}",
                (axle_x, y * 0.602, 0.373),
                "ball joint and pivot bushings",
            )
            arm.part(
                f"arm_{wheel}",
                f"{key} lower arm",
                f"Càng dưới {vi}",
                "forged steel",
                5.37,
                (axle_x, y * 0.511, 0.214),
                (0.302, 0.352, 0.072),
                Mount(PIVOT, 2, "-z"),
            )
            arm.part(
                f"knuckle_{wheel}",
                f"{key} knuckle",
                f"Ngõng trục {vi}",
                "cast aluminium",
                3.81,
                (axle_x, y * 0.641, 0.331),
                (0.128, 0.064, 0.261),
                Mount(PIVOT, 2, inner),
            )
            arm.part(
                f"hub_{wheel}",
                f"{key} hub and bearing",
                f"Moay ơ và ổ bi {vi}",
                "bearing steel",
                3.58,
                (axle_x, y * 0.685, 0.32),
                (0.133, 0.072, 0.133),
                Mount(FRAME, 4, inner, 0.047),
            )
            arm.part(
                f"damper_{wheel}",
                f"{key} damper",
                f"Giảm chấn {vi}",
                "steel and hydraulic oil",
                4.18,
                (axle_x, y * 0.598, 0.554),
                (0.073, 0.073, 0.397),
                Mount(NUT, 3, "+z", 0.025),
            )
            arm.part(
                f"spring_{wheel}",
                f"{key} coil spring",
                f"Lò xo {vi}",
                "spring steel",
                2.86,
                (axle_x, y * 0.598, 0.582),
                (0.141, 0.141, 0.244),
                "preloaded spring seats",
            )
            arm.part(
                f"link_{wheel}",
                f"{key} stabilizer link",
                f"Rô tuyn cân bằng {vi}",
                "steel",
                0.63,
                (axle_x - 0.19, y * 0.638, 0.349),
                (0.032, 0.032, 0.144),
                Mount(NUT, 2, inner),
            )
            stop = brakes.assembly(
                f"disc_{wheel}",
                f"{key} brake",
                f"Phanh {vi}",
                (axle_x, y * 0.715, 0.32),
                "hub face sandwiched by rim",
            )
            diameter = 0.302 if x > 0 else 0.274
            stop.part(
                f"rotor_{wheel}",
                f"{key} brake disc",
                f"Đĩa phanh {vi}",
                "grey iron",
                7.45 if x > 0 else 5.25,
                (axle_x, y * 0.713, 0.32),
                (diameter, 0.026, diameter),
                "clamped by wheel bolt preload",
            )
            stop.part(
                f"caliper_{wheel}",
                f"{key} brake caliper",
                f"Cùm phanh {vi}",
                "aluminium and steel",
                3.88,
                (axle_x - 0.12, y * 0.705, 0.32),
                (0.087, 0.103, 0.132),
                Mount(FRAME, 2, inner),
            )
            for suffix, en, desc, lateral in (
                ("in", "inner", "trong", 0.69),
                ("out", "outer", "ngoài", 0.736),
            ):
                stop.part(
                    f"pad_{wheel}_{suffix}",
                    f"{key} {en} pad",
                    f"Má phanh {desc} {vi}",
                    "organic friction compound",
                    0.368,
                    (axle_x - 0.113, y * lateral, 0.32),
                    (0.052, 0.018, 0.101),
                    "sliding dovetail seat",
                )
            stop.part(
                f"speed_{wheel}",
                f"{key} speed sensor",
                f"Cảm biến tốc độ bánh {vi}",
                "polyamide and copper",
                0.054,
                (axle_x + 0.042, y * 0.653, 0.37),
                (0.027, 0.025, 0.035),
                Mount(SMALL, 1, inner),
            )
            stop.part(
                f"pipe_{wheel}",
                f"{key} brake line",
                f"Ống phanh {vi}",
                "steel and braided rubber",
                0.46,
                ((axle_x + 1.07) / 2, y * 0.53, 0.246),
                (abs(axle_x - 1.07), 0.033, 0.019),
                "swaged hose and flared port",
            )
    control = brakes.assembly(
        "boost",
        "Brake actuation",
        "Dẫn động phanh",
        (0.81, 0.354, 0.58),
        "isolated mounts on firewall",
    )
    control.part(
        "pedal",
        "Brake pedal and tandem master cylinder",
        "Bàn đạp phanh và xi lanh chính kép",
        "aluminium and steel",
        3.08,
        (0.83, 0.364, 0.544),
        (0.259, 0.117, 0.323),
        Mount(NUT, 4, "-x"),
    )
    control.part(
        "brake_a",
        "Primary brake modulator",
        "Bộ điều áp phanh chính",
        "aluminium and copper",
        3.46,
        (1.079, 0.393, 0.659),
        (0.146, 0.211, 0.176),
        Mount(BOLT, 3),
    )
    control.part(
        "brake_b",
        "Independent brake accumulator",
        "Bộ tích áp phanh dự phòng",
        "aluminium and copper",
        3.1,
        (1.075, -0.371, 0.622),
        (0.151, 0.191, 0.154),
        Mount(BOLT, 3),
    )
    control.part(
        "parking",
        "Mechanical parking brake linkage",
        "Cơ cấu phanh đỗ cơ khí",
        "steel",
        1.76,
        (-0.251, 0, 0.384),
        (0.506, 0.074, 0.098),
        Mount(BOLT, 2),
    )


def steering(bom: Inventory) -> None:
    system = bom.system(
        "steering", "Steering", "Hệ thống lái", (1.1, 0.234, 0.474), "splined steering shaft"
    )
    gear = system.assembly(
        "rack_unit",
        "Rack and tie rods",
        "Thước lái và thanh kéo",
        (1.143, 0, 0.348),
        "bushed subframe saddles",
    )
    gear.part(
        "rack",
        "Rack and pinion",
        "Thanh răng và bánh răng",
        "steel and aluminium",
        7.1,
        (1.143, 0, 0.342),
        (0.103, 0.983, 0.093),
        Mount(FRAME, 4, "-z"),
    )
    for side, label, vn, y in SIDES:
        gear.part(
            f"rod_{side}",
            f"{label.title()} tie rod",
            f"Thanh kéo {vn}",
            "steel",
            1.37,
            (1.203, y * 0.566, 0.332),
            (0.042, 0.221, 0.045),
            "ball stud interference taper",
        )
    gear.part(
        "eps_a",
        "Primary steering assist",
        "Trợ lực lái chính",
        "steel and copper",
        3.32,
        (1.102, 0.298, 0.442),
        (0.137, 0.217, 0.104),
        Mount(BOLT, 3),
    )
    gear.part(
        "eps_b",
        "Reserve steering assist",
        "Trợ lực lái dự phòng",
        "steel and copper",
        3.05,
        (1.102, -0.298, 0.442),
        (0.137, 0.217, 0.104),
        Mount(BOLT, 3),
    )
    driver = system.assembly(
        "hand_controls",
        "Steering controls",
        "Cụm điều khiển lái",
        (0.556, 0.364, 0.806),
        "collapsible column cradle",
    )
    driver.part(
        "column",
        "Collapsible steering column",
        "Trục lái tự thu",
        "steel",
        4.61,
        (0.773, 0.364, 0.71),
        (0.416, 0.079, 0.235),
        Mount(BOLT, 4, "-x"),
    )
    driver.part(
        "steering_wheel",
        "Steering wheel",
        "Vô lăng",
        "magnesium and polyurethane",
        1.78,
        (0.517, 0.364, 0.848),
        (0.064, 0.361, 0.361),
        Mount(FRAME, 1, "-x"),
    )


def front_drive(bom: Inventory) -> None:
    shaft = bom.system(
        "driveline", "Final drive", "Truyền lực", (1.35, 0, 0.32), "splined output shafts"
    )
    diff = shaft.assembly(
        "final_drive",
        "Front differential",
        "Vi sai trước",
        (1.35, 0.211, 0.352),
        "bearing fit in transmission case",
    )
    diff.part(
        "cage",
        "Differential carrier and gear set",
        "Vỏ vi sai và bộ bánh răng",
        "case hardened steel",
        9.62,
        (1.35, 0.211, 0.352),
        (0.202, 0.196, 0.199),
        "carrier bearings pressed in",
    )
    for side, label, vn, y in SIDES:
        length = 0.361 if y > 0 else 0.783
        drive = shaft.assembly(
            f"drive_{side}",
            f"{label.title()} half-shaft",
            f"Bán trục {vn}",
            (1.35, 0.455 * y, 0.32),
            "plunging spline",
        )
        drive.part(
            f"shaft_{side}",
            f"{label.title()} axle shaft",
            f"Trục dẫn động {vn}",
            "hollow steel",
            2.26 if y > 0 else 3.75,
            (1.35, 0.211 + y * (length / 2 + 0.067), 0.32),
            (0.039, length, 0.039),
            "splined engagement",
        )
        for suffix, en, desc, lateral in (
            ("in", "inner", "trong", 0.211 + y * 0.09),
            ("out", "outer", "ngoài", 0.612 * y),
        ):
            drive.part(
                f"cv_{side}_{suffix}",
                f"{label.title()} {en} CV joint",
                f"Khớp đồng tốc {desc} {vn}",
                "steel and grease",
                2.38,
                (1.35, lateral, 0.32),
                (0.101, 0.105, 0.101),
                "staked bearing race",
            )
