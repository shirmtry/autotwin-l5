"""Four-door shell, passenger cell and load paths of the Aster S."""

from .inventory import BOLT, CLIP, FRAME, NUT, SMALL, Inventory, Mount

SIDES = (("l", "left", "trái", 1), ("r", "right", "phải", -1))
ENDS = (("f", "front", "trước", 1), ("r", "rear", "sau", -1))


def shell(bom: Inventory) -> None:
    body = bom.system(
        "body",
        "Body and glazing",
        "Thân vỏ và kính",
        (0, 0, 0.83),
        "bonded and welded to passenger cell",
    )
    upper = body.assembly(
        "canopy",
        "Roof and glazing",
        "Mui và kính cố định",
        (-0.18, 0, 1.35),
        "spot welds to roof rails",
    )
    upper.part(
        "roof",
        "Roof panel",
        "Tấm nóc",
        "painted steel",
        11.3,
        (-0.2, 0, 1.425),
        (1.85, 1.39, 0.043),
        "spot welded seam",
    )
    upper.part(
        "windscreen",
        "Windscreen",
        "Kính chắn gió",
        "laminated glass",
        13.4,
        (0.67, 0, 1.173),
        (0.55, 1.55, 0.471),
        "urethane bonded perimeter",
    )
    upper.part(
        "backlight",
        "Rear window",
        "Kính hậu",
        "tempered glass",
        8.1,
        (-1.205, 0, 1.158),
        (0.55, 1.52, 0.494),
        "urethane bonded perimeter",
    )
    upper.part(
        "wiper",
        "Wiper motor and linkage",
        "Mô tơ và cơ cấu gạt mưa",
        "steel and polymer",
        2.8,
        (0.94, 0, 0.904),
        (0.105, 1.22, 0.055),
        Mount(NUT, 3),
    )
    ends = body.assembly(
        "closures", "Bonnet and boot", "Nắp ca pô và cốp", (0, 0, 0.88), "hinge pin articulation"
    )
    ends.part(
        "hood",
        "Hood panel and inner frame",
        "Nắp ca pô có khung trong",
        "painted aluminium",
        14.2,
        (1.527, 0, 0.862),
        (1.127, 1.48, 0.055),
        Mount(BOLT, 4, "-z"),
    )
    ends.part(
        "deck",
        "Boot lid",
        "Nắp cốp",
        "painted steel",
        13.4,
        (-1.775, 0, 0.864),
        (0.766, 1.49, 0.062),
        Mount(BOLT, 4, "-z"),
    )
    ends.part(
        "grille",
        "Radiator grille",
        "Lưới tản nhiệt",
        "ABS",
        1.8,
        (2.206, 0, 0.608),
        (0.044, 0.942, 0.33),
        Mount(CLIP, 6, "+x"),
    )
    for end, label, vn, x in ENDS:
        face = "+x" if x > 0 else "-x"
        ends.part(
            f"bumper_{end}",
            f"{label.title()} bumper cover",
            f"Vỏ cản {vn}",
            "painted polypropylene",
            5.1,
            (x * 2.202, 0, 0.394),
            (0.158, 1.75, 0.255),
            Mount(CLIP, 8, face),
        )
        ends.part(
            f"latch_{end}",
            f"{label.title()} latch",
            f"Khóa nắp {vn}",
            "steel",
            0.57,
            (x * 2.07, 0, 0.733),
            (0.06, 0.098, 0.07),
            Mount(SMALL, 2, face),
        )
        ends.part(
            f"valance_{end}",
            f"Lower {label} air dam",
            f"Ốp gầm {vn}",
            "thermoplastic",
            2.1,
            (x * 2.03, 0, 0.212),
            (0.395, 1.58, 0.036),
            Mount(CLIP, 6, "-z"),
        )
    for side, label, vn, y in SIDES:
        face = "+y" if y > 0 else "-y"
        door = body.assembly(
            f"closures_{side}",
            f"{label.title()} doors",
            f"Cửa bên {vn}",
            (0, 0.82 * y, 0.73),
            "hinges pinned to pillars",
        )
        door.part(
            f"mirror_{side}",
            f"{label.title()} mirror",
            f"Gương bên {vn}",
            "polyamide and glass",
            1.21,
            (0.725, 0.846 * y, 1.014),
            (0.162, 0.104, 0.106),
            Mount(NUT, 3, face),
        )
        for end, position, loc, x in ENDS:
            key = end + side
            corner = f"{position.title()} {label}"
            site = f"{loc} {vn}"
            # The two doors share a centre pillar and clear the wheel arches.
            dx = 0.415 if x > 0 else -0.493
            width = 0.923 if x > 0 else 0.831
            door.part(
                f"door_{key}",
                f"{corner} door shell",
                f"Khung cửa {site}",
                "painted steel",
                18.7 if x > 0 else 16.6,
                (dx, 0.837 * y, 0.612),
                (width, 0.095, 0.658),
                Mount(BOLT, 4, face),
            )
            door.part(
                f"glass_{key}",
                f"{corner} door window",
                f"Kính cửa {site}",
                "tempered glass",
                4.26,
                (dx, 0.771 * y, 1.156),
                (width - 0.049, 0.022, 0.419),
                "bonded into guided channel",
            )
            door.part(
                f"guide_{key}",
                f"{corner} manual window regulator",
                f"Cơ cấu nâng kính tay {site}",
                "steel and acetal",
                2.15,
                (dx, 0.773 * y, 0.663),
                (0.34, 0.031, 0.37),
                Mount(SMALL, 4, face),
            )
            door.part(
                f"catch_{key}",
                f"{corner} door latch and handle",
                f"Khóa và tay nắm cửa {site}",
                "steel and ABS",
                1.46,
                (dx - 0.314, 0.881 * y, 0.823),
                (0.144, 0.031, 0.045),
                Mount(SMALL, 2, face),
            )
            door.part(
                f"seal_{key}",
                f"{corner} door seal",
                f"Gioăng cửa {site}",
                "EPDM",
                0.71,
                (dx, 0.789 * y, 0.895),
                (width, 0.015, 0.018),
                "adhesive bead",
            )
            ends.part(
                f"fender_{key}",
                f"{corner} wheel arch",
                f"Vòm bánh {site}",
                "painted steel",
                6.1 if x > 0 else 8.3,
                (x * 1.474, 0.823 * y, 0.77),
                (1.101, 0.132, 0.184),
                Mount(SMALL, 5, face),
            )
            ends.part(
                f"corner_{key}",
                f"{corner} bumper return",
                f"Góc cản {site}",
                "polypropylene and foam",
                2.8,
                (x * 1.946, 0.83 * y, 0.523),
                (0.474, 0.13, 0.435),
                Mount(CLIP, 4, face),
            )
            ends.part(
                f"hinge_{key}",
                f"{corner} lid hinge",
                f"Bản lề nắp {site}",
                "steel",
                0.71,
                (0.991 if x > 0 else -1.479, 0.61 * y, 0.806),
                (0.18, 0.073, 0.049),
                Mount(BOLT, 2),
            )


def chassis(bom: Inventory) -> None:
    frame = bom.system("chassis", "Chassis", "Khung gầm", (0, 0, 0.31), "welded monocoque")
    cell = frame.assembly(
        "cell",
        "Passenger cell",
        "Khung khoang hành khách",
        (0, 0, 0.36),
        "spot welded and seam sealed",
    )
    cell.part(
        "floor",
        "Stamped floor and central tunnel",
        "Sàn dập và hầm giữa",
        "high strength steel",
        61.2,
        (-0.19, 0, 0.266),
        (2.54, 1.526, 0.08),
        "seam weld",
    )
    cell.part(
        "firewall",
        "Firewall and scuttle",
        "Vách khoang máy",
        "steel and acoustic fibre",
        23.3,
        (0.927, 0, 0.59),
        (0.079, 1.61, 0.68),
        "welded flange",
    )
    cell.part(
        "rear_wall",
        "Rear bulkhead and parcel shelf",
        "Vách sau và kệ hành lý",
        "steel",
        16.5,
        (-1.079, 0, 0.661),
        (0.109, 1.461, 0.528),
        "spot welded flange",
    )
    cell.part(
        "trunk_floor",
        "Boot floor pan",
        "Sàn khoang hành lý",
        "steel",
        18.5,
        (-1.699, 0, 0.314),
        (1.023, 1.34, 0.101),
        "seam weld",
    )
    for side, label, vn, y in SIDES:
        cell.part(
            f"sill_{side}",
            f"{label.title()} rocker beam",
            f"Dầm bậc cửa {vn}",
            "high strength steel",
            14.9,
            (0, y * 0.787, 0.231),
            (1.994, 0.124, 0.115),
            "continuous weld",
        )
        cell.part(
            f"rail_{side}",
            f"{label.title()} roof rail",
            f"Dầm mui {vn}",
            "steel",
            6.8,
            (-0.215, y * 0.688, 1.381),
            (1.833, 0.058, 0.054),
            "welded seam",
        )
        for pillar, x, mass in (("A", 0.71, 6.2), ("B", -0.062, 8.65), ("C", -1.067, 9.15)):
            cell.part(
                f"pillar_{pillar.lower()}_{side}",
                f"{label.title()} {pillar}-pillar",
                f"Trụ {pillar} {vn}",
                "hot formed steel",
                mass,
                (x, y * 0.759, 0.91),
                (0.079 if pillar != "C" else 0.151, 0.066, 0.94),
                "spot weld",
            )
        for end, loc, pos, x in ENDS:
            cell.part(
                f"rail_{end}{side}",
                f"{loc.title()} {label} longitudinal rail",
                f"Dầm dọc {pos} {vn}",
                "box section steel",
                9.7,
                (1.523 * x, 0.476 * y, 0.354),
                (1.2, 0.094, 0.122),
                "laser weld",
            )
    for end, label, vn, x in ENDS:
        module = frame.assembly(
            f"support_{end}",
            f"{label.title()} frame module",
            f"Khung phụ {vn}",
            (x * 1.35, 0, 0.27),
            "elastomer isolated mounts",
        )
        module.part(
            f"subframe_{end}",
            f"{label.title()} subframe",
            f"Giá khung phụ {vn}",
            "welded steel",
            31.2 if x > 0 else 23.4,
            (x * 1.35, 0, 0.241),
            (0.651, 1.16, 0.098),
            Mount(FRAME, 6, "-z"),
        )
        module.part(
            f"impact_{end}",
            f"{label.title()} crash beam",
            f"Dầm hấp thụ va chạm {vn}",
            "aluminium extrusion",
            7.6,
            (2.12 * x, 0, 0.479),
            (0.081, 1.546, 0.139),
            Mount(FRAME, 4, "+x" if x > 0 else "-x"),
        )
        module.part(
            f"shield_{end}",
            f"{label.title()} splash shield",
            f"Chắn bùn gầm {vn}",
            "polypropylene",
            2.4,
            (1.35 * x, 0, 0.158),
            (0.93, 1.17, 0.012),
            Mount(CLIP, 8, "-z"),
        )
