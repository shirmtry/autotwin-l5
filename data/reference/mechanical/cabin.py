"""Interior, restraints, instrument panel, HVAC and networked equipment."""

from .inventory import BOLT, CLIP, FRAME, SCREW, SMALL, Inventory, Mount
from .structure import ENDS, SIDES


def low_voltage(bom: Inventory) -> None:
    power = bom.system(
        "low_voltage",
        "Low voltage power",
        "Điện hạ áp 12 V",
        (0.225, 0.497, 0.443),
        "insulated tray mounting",
    )
    supply = power.assembly(
        "supplies",
        "Primary and reserve supplies",
        "Nguồn chính và dự phòng",
        (0.297, 0.473, 0.421),
        "isolated battery trays",
    )
    supply.part(
        "battery_a",
        "Primary 12 V storage",
        "Ắc quy chính 12 V",
        "lead, electrolyte and polymer",
        16.34,
        (1.4, 0.6, 0.65),
        (0.265, 0.172, 0.182),
        Mount(BOLT, 2),
    )
    supply.part(
        "battery_b",
        "Reserve 12 V storage",
        "Bộ pin dự phòng 12 V",
        "LFP cells and enclosure",
        6.82,
        (-1.7, -0.5, 0.45),
        (0.248, 0.163, 0.144),
        Mount(BOLT, 4),
    )
    supply.part(
        "regulator",
        "Regulated belt starter-generator",
        "Máy phát kiêm khởi động có điều áp",
        "aluminium, copper and steel",
        9.76,
        (1.612, -0.511, 0.457),
        (0.188, 0.14, 0.174),
        Mount(FRAME, 3, "-y"),
    )
    supply.part(
        "belt",
        "Accessory drive belt",
        "Dây đai phụ tải",
        "reinforced EPDM",
        0.483,
        (1.484, -0.414, 0.484),
        (0.351, 0.022, 0.255),
        "preloaded pulley grooves",
    )
    supply.part(
        "pulley",
        "Accessory pulley and tensioner",
        "Puli và tăng đai",
        "steel and rubber",
        2.36,
        (1.479, -0.406, 0.421),
        (0.145, 0.047, 0.144),
        Mount(FRAME, 1, "-y"),
    )
    supply.part(
        "distribution_a",
        "Primary junction box",
        "Hộp phân phối chính",
        "copper and polyamide",
        2.14,
        (1.103, 0.557, 0.681),
        (0.214, 0.174, 0.127),
        Mount(SMALL, 4),
    )
    supply.part(
        "distribution_b",
        "Reserve junction box",
        "Hộp phân phối dự phòng",
        "copper and polyamide",
        1.17,
        (-1.539, -0.46, 0.45),
        (0.069, 0.177, 0.128),
        Mount(SMALL, 2),
    )
    route = power.assembly(
        "wiring", "Body wiring", "Dây dẫn thân xe", (0, 0.584, 0.359), "insulated routing troughs"
    )
    route.part(
        "loom",
        "Twin-branch harness, plugs, contacts and grounds",
        "Bó dây hai nhánh, giắc, chân và điểm mát",
        "copper, XLPE, PA and textile",
        11.28,
        (0, 0.571, 0.328),
        (3.855, 0.045, 0.044),
        Mount(CLIP, 22),
    )
    route.part(
        "bcm",
        "Body controller",
        "Bộ điều khiển thân xe",
        "polymer and PCB",
        0.83,
        (0.786, 0.544, 0.713),
        (0.166, 0.166, 0.053),
        Mount(SMALL, 3),
    )
    lighting = bom.system(
        "lighting", "Exterior lighting", "Đèn ngoài xe", (0, 0, 0.691), "gasketed lamp carriers"
    )
    for end, name, vi, x in ENDS:
        face = "+x" if x > 0 else "-x"
        group = lighting.assembly(
            f"lights_{end}",
            f"{name.title()} light pair",
            f"Cụm đèn {vi}",
            (x * 2.124, 0, 0.711),
            "indexed body apertures",
        )
        for side, label, vn, y in SIDES:
            group.part(
                f"lamp_{end}{side}",
                f"{name.title()} {label} LED unit",
                f"Đèn LED {vi} {vn}",
                "polycarbonate and aluminium",
                3.57 if x > 0 else 1.98,
                (x * 2.134, 0.644 * y, 0.722),
                (0.167, 0.412, 0.166),
                Mount(SMALL, 3, face),
            )


def cabin(bom: Inventory) -> None:
    trim = bom.system(
        "interior", "Interior", "Nội thất", (-0.218, 0, 0.651), "reinforced floor and trim rails"
    )
    for side, label, vn, y in SIDES:
        seat = trim.assembly(
            f"front_seat_{side}",
            f"{label.title()} front seat",
            f"Ghế trước {vn}",
            (0.086, 0.379 * y, 0.698),
            "locking slide rails",
        )
        seat.part(
            f"slider_{side}",
            f"{label.title()} seat frame and rails",
            f"Khung và ray ghế {vn}",
            "steel",
            9.2,
            (0.124, 0.379 * y, 0.364),
            (0.458, 0.391, 0.084),
            Mount(FRAME, 4),
        )
        seat.part(
            f"cushion_{side}",
            f"{label.title()} front cushion",
            f"Đệm ghế trước {vn}",
            "foam and fabric",
            4.63,
            (0.106, 0.379 * y, 0.496),
            (0.493, 0.472, 0.161),
            "integral rail tabs",
        )
        seat.part(
            f"backrest_{side}",
            f"{label.title()} reclining backrest",
            f"Tựa lưng trước {vn}",
            "steel, foam and fabric",
            7.59,
            (-0.128, 0.379 * y, 0.795),
            (0.138, 0.473, 0.572),
            Mount(BOLT, 4, "-x"),
        )
        seat.part(
            f"headrest_{side}",
            f"{label.title()} head restraint",
            f"Tựa đầu trước {vn}",
            "steel and foam",
            1.38,
            (-0.136, 0.379 * y, 1.176),
            (0.108, 0.225, 0.159),
            "locking guide sockets",
        )
    bench = trim.assembly(
        "bench",
        "Three-place rear seat",
        "Băng ghế sau ba chỗ",
        (-0.747, 0, 0.622),
        "floor hooks and pivot brackets",
    )
    bench.part(
        "bench_cushion",
        "Rear cushion and bracket",
        "Đệm sau và giá đỡ",
        "foam, steel and fabric",
        11.92,
        (-0.706, 0, 0.52),
        (0.481, 1.358, 0.144),
        Mount(BOLT, 4),
    )
    bench.part(
        "bench_back",
        "Rear seat back",
        "Tựa lưng sau",
        "steel, foam and fabric",
        15.34,
        (-0.958, 0, 0.801),
        (0.111, 1.342, 0.488),
        Mount(FRAME, 4, "-x"),
    )
    for i, lateral in enumerate((0.423, 0.0, -0.423), 1):
        bench.part(
            f"headrest_rear_{i}",
            f"Rear head restraint {i}",
            f"Tựa đầu sau {i}",
            "steel and foam",
            1.16,
            (-0.961, lateral, 1.138),
            (0.113, 0.211, 0.148),
            "locking guide sockets",
        )
    liners = trim.assembly(
        "trim_panels",
        "Instrument panel and trim",
        "Bảng táp lô và ốp",
        (0.182, 0, 0.804),
        "concealed locating lugs",
    )
    liners.part(
        "dashboard",
        "Dashboard and cross car beam",
        "Táp lô và dầm ngang",
        "steel and padded polymer",
        19.48,
        (0.743, 0, 0.832),
        (0.266, 1.461, 0.219),
        Mount(BOLT, 6, "-x"),
    )
    liners.part(
        "storage",
        "Glove compartment",
        "Hộc đựng đồ",
        "polypropylene",
        2.71,
        (0.744, -0.418, 0.668),
        (0.26, 0.411, 0.152),
        Mount(SCREW, 4, "-x"),
    )
    liners.part(
        "console",
        "Centre console",
        "Bệ điều khiển trung tâm",
        "polypropylene and fabric",
        6.23,
        (0.133, 0, 0.468),
        (0.853, 0.184, 0.149),
        Mount(SMALL, 4),
    )
    liners.part(
        "insulation",
        "Cabin sound deadening mat",
        "Thảm cách âm khoang xe",
        "bitumen composite",
        12.42,
        (-0.084, 0, 0.311),
        (1.988, 1.429, 0.009),
        "pressure sensitive adhesive",
    )
    liners.part(
        "carpet",
        "Floor carpet",
        "Thảm sàn",
        "polyester and felt",
        6.53,
        (-0.084, 0, 0.323),
        (1.986, 1.431, 0.013),
        Mount(CLIP, 8),
    )
    liners.part(
        "headliner",
        "Headliner",
        "Trần nỉ",
        "fabric and fibreboard",
        3.26,
        (-0.182, 0, 1.385),
        (1.603, 1.286, 0.018),
        Mount(CLIP, 8, "-z"),
    )
    liners.part(
        "trunk_liner",
        "Boot liner",
        "Lót khoang hành lý",
        "felt and fibreboard",
        4.12,
        (-1.703, 0, 0.376),
        (0.923, 1.308, 0.02),
        Mount(CLIP, 4),
    )
    for side, label, vn, y in SIDES:
        for end, position, loc, x in ENDS:
            liners.part(
                f"trim_{end}{side}",
                f"{position.title()} {label} trim",
                f"Ốp cửa {loc} {vn}",
                "polypropylene and fabric",
                3.93,
                (0.415 if x > 0 else -0.493, 0.731 * y, 0.618),
                (0.833 if x > 0 else 0.785, 0.046, 0.515),
                Mount(CLIP, 8, "-y" if y > 0 else "+y"),
            )


def climate(bom: Inventory) -> None:
    air = bom.system(
        "hvac",
        "Heating and air conditioning",
        "Điều hòa và sưởi",
        (0.875, -0.215, 0.532),
        "sealed bulkhead pass-through",
    )
    unit = air.assembly(
        "airbox_hvac",
        "Cabin climate unit",
        "Hộp điều hòa",
        (0.784, -0.154, 0.563),
        "firewall studs",
    )
    unit.part(
        "hvac_unit",
        "Blower, evaporator, heater core and controller",
        "Quạt gió, giàn lạnh, két sưởi và điều khiển",
        "aluminium, copper and polymer",
        10.38,
        (0.782, -0.117, 0.548),
        (0.169, 0.388, 0.292),
        Mount(BOLT, 4, "-x"),
    )
    unit.part(
        "ducts",
        "Cabin air distribution ducts",
        "Ống phân phối gió",
        "polypropylene",
        3.21,
        (0.734, 0, 0.899),
        (0.147, 1.369, 0.074),
        Mount(CLIP, 6),
    )
    loop = air.assembly(
        "refrigeration",
        "Refrigerant circuit",
        "Mạch môi chất lạnh",
        (1.719, -0.328, 0.538),
        "sealed line unions",
    )
    loop.part(
        "compressor",
        "Belt-driven compressor",
        "Máy nén dẫn động đai",
        "aluminium and steel",
        6.18,
        (1.302, -0.45, 0.401),
        (0.168, 0.135, 0.157),
        Mount(FRAME, 3, "-y"),
    )
    loop.part(
        "condenser",
        "Condenser with dryer",
        "Giàn nóng và phin lọc",
        "aluminium",
        3.91,
        (2.026, 0, 0.554),
        (0.031, 0.852, 0.394),
        Mount(SMALL, 4, "+x"),
    )
    loop.part(
        "refrigerant",
        "Refrigerant lines and charge",
        "Đường ống và môi chất",
        "aluminium and refrigerant",
        2.21,
        (1.426, -0.57, 0.511),
        (1.192, 0.035, 0.038),
        Mount(CLIP, 4),
    )


def restraint(bom: Inventory) -> None:
    safety = bom.system(
        "safety",
        "Occupant protection",
        "An toàn hành khách",
        (-0.199, 0, 0.65),
        "reinforced passenger cell anchors",
    )
    belts = safety.assembly(
        "belts",
        "Restraint belts",
        "Dây đai an toàn",
        (-0.355, 0, 0.552),
        "reinforced anchor bosses",
    )
    bags = safety.assembly(
        "airbags", "Airbag modules", "Cụm túi khí", (0.447, 0, 0.827), "indexed module sockets"
    )
    bags.part(
        "srs",
        "Restraint controller",
        "Bộ điều khiển túi khí",
        "aluminium and PCB",
        0.73,
        (0.042, 0, 0.349),
        (0.162, 0.127, 0.039),
        Mount(SMALL, 3),
    )
    bags.part(
        "driver_bag",
        "Driver airbag cassette",
        "Túi khí người lái",
        "nylon and steel",
        1.93,
        (0.471, 0.364, 0.848),
        (0.047, 0.147, 0.134),
        Mount(SMALL, 2, "-x"),
    )
    bags.part(
        "passenger_bag",
        "Passenger airbag cassette",
        "Túi khí hành khách",
        "nylon and steel",
        3.13,
        (0.715, -0.411, 0.848),
        (0.154, 0.292, 0.138),
        Mount(BOLT, 4, "-x"),
    )
    for side, label, vn, y in SIDES:
        bags.part(
            f"curtain_{side}",
            f"{label.title()} curtain airbag",
            f"Túi khí rèm {vn}",
            "nylon and steel",
            2.31,
            (-0.211, y * 0.648, 1.352),
            (1.578, 0.049, 0.052),
            Mount(SMALL, 5, "-z"),
        )
        for end, position, loc, x in ENDS:
            belts.part(
                f"belt_{end}{side}",
                f"{position.title()} {label} belt and buckle",
                f"Đai và khóa {loc} {vn}",
                "polyester and steel",
                1.88,
                (-0.163 if x > 0 else -0.938, y * 0.683, 0.655),
                (0.087, 0.052, 0.542),
                Mount(FRAME, 3, "-y" if y > 0 else "+y"),
            )
    belts.part(
        "centre_belt",
        "Rear centre belt and buckle",
        "Đai và khóa giữa hàng sau",
        "polyester and steel",
        1.64,
        (-0.936, 0.133, 0.703),
        (0.065, 0.042, 0.474),
        Mount(FRAME, 3, "+x"),
    )


def information(bom: Inventory) -> None:
    driver = bom.system(
        "adas", "Driver assistance", "Hỗ trợ lái", (0.544, 0, 0.934), "calibrated sensor brackets"
    )
    sensors = driver.assembly(
        "sensor_suite",
        "External perception",
        "Cảm nhận ngoại cảnh",
        (1.248, 0, 1.161),
        "alignment dowels",
    )
    sensors.part(
        "camera",
        "Forward camera",
        "Camera trước",
        "polymer and optical glass",
        0.317,
        (0.473, 0, 1.327),
        (0.084, 0.142, 0.062),
        "bonded windscreen bracket",
    )
    sensors.part(
        "lidar",
        "Roofline lidar",
        "Lidar mép nóc",
        "aluminium and glass",
        1.43,
        (0.682, 0, 1.405),
        (0.122, 0.231, 0.078),
        Mount(SMALL, 4),
    )
    sensors.part(
        "radar",
        "Forward radar",
        "Radar trước",
        "polyamide and PCB",
        0.546,
        (2.147, 0, 0.623),
        (0.052, 0.127, 0.099),
        Mount(SMALL, 3, "+x"),
    )
    motion = driver.assembly(
        "nav",
        "Navigation and computation",
        "Định vị và tính toán",
        (0, 0, 0.546),
        "isolated electronics trays",
    )
    motion.part(
        "gnss",
        "GNSS receiver",
        "Bộ thu GNSS",
        "ceramic and ABS",
        0.197,
        (-0.919, 0, 1.431),
        (0.107, 0.085, 0.054),
        "bonded roof socket",
    )
    motion.part(
        "imu",
        "Inertial measurement unit",
        "Bộ đo quán tính",
        "aluminium and PCB",
        0.206,
        (-0.126, 0, 0.339),
        (0.078, 0.067, 0.034),
        Mount(SCREW, 3),
    )
    motion.part(
        "compute_a",
        "Primary computer",
        "Máy tính chính",
        "aluminium and PCB",
        2.91,
        (0.45, -0.3, 0.7),
        (0.195, 0.27, 0.069),
        Mount(SMALL, 4),
    )
    motion.part(
        "compute_b",
        "Fallback computer",
        "Máy tính dự phòng",
        "aluminium and PCB",
        1.49,
        (-0.8, 0.3, 0.443),
        (0.133, 0.217, 0.044),
        Mount(SMALL, 4),
    )
    media = bom.system(
        "infotainment", "Infotainment", "Thông tin giải trí", (0.616, 0, 0.863), "dashboard rails"
    )
    screen = media.assembly(
        "cockpit",
        "Cockpit electronics",
        "Điện tử buồng lái",
        (0.612, 0, 0.843),
        "dashboard locating pins",
    )
    screen.part(
        "display",
        "Display, instrument and audio unit",
        "Màn hình, bảng đồng hồ và âm thanh",
        "aluminium, glass and PCB",
        3.86,
        (0.571, -0.016, 0.889),
        (0.054, 0.328, 0.192),
        Mount(SCREW, 4, "-x"),
    )
    for side, label, vn, y in SIDES:
        screen.part(
            f"speaker_{side}",
            f"{label.title()} passive speaker",
            f"Loa thụ động {vn}",
            "ferrite and fibre",
            1.18,
            (0.63, 0.711 * y, 0.504),
            (0.148, 0.062, 0.148),
            Mount(SCREW, 4, "-y" if y > 0 else "+y"),
        )
