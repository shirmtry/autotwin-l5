"""Combustion-only equipment of the transverse, front-drive Aster S."""

from .inventory import BOLT, CLIP, FRAME, NUT, SMALL, Inventory, Mount


def engine(bom: Inventory) -> None:
    motor = bom.system(
        "engine",
        "Gasoline engine",
        "Động cơ xăng",
        (1.495, -0.113, 0.526),
        "elastomer isolated cradle",
    )
    lower = motor.assembly(
        "short_block",
        "Short block",
        "Thân động cơ",
        (1.496, -0.113, 0.491),
        "cast-in bearing saddles",
    )
    lower.part(
        "block",
        "Cylinder block with liners",
        "Thân máy và ống lót",
        "aluminium and iron",
        36.42,
        (1.496, -0.113, 0.532),
        (0.296, 0.453, 0.218),
        Mount(FRAME, 4, "-z"),
    )
    lower.part(
        "crank",
        "Crankshaft with main bearings",
        "Trục khuỷu và bạc chính",
        "forged steel",
        13.32,
        (1.496, -0.113, 0.42),
        (0.151, 0.481, 0.151),
        "hydrodynamic bearing seats",
    )
    lower.part(
        "pan",
        "Oil sump",
        "Cácte dầu",
        "aluminium",
        3.24,
        (1.496, -0.113, 0.345),
        (0.276, 0.405, 0.086),
        Mount(SMALL, 10, "-z"),
    )
    lower.part(
        "oil",
        "Engine oil fill",
        "Dầu bôi trơn động cơ",
        "lubricant",
        3.64,
        (1.496, -0.113, 0.341),
        (0.231, 0.352, 0.054),
        "contained in sump and galleries",
    )
    lower.part(
        "oil_pump",
        "Oil pump and filter",
        "Bơm dầu và bộ lọc",
        "steel and aluminium",
        2.63,
        (1.61, -0.351, 0.435),
        (0.128, 0.076, 0.12),
        Mount(BOLT, 3, "-y"),
    )
    lower.part(
        "timing",
        "Timing chain cassette",
        "Cụm xích cam",
        "steel and nylon",
        3.81,
        (1.496, -0.383, 0.564),
        (0.202, 0.056, 0.339),
        Mount(SMALL, 6, "-y"),
    )
    lower.part(
        "flexplate",
        "Drive flexplate",
        "Đĩa dẫn động",
        "steel",
        3.77,
        (1.496, 0.15, 0.42),
        (0.264, 0.026, 0.264),
        Mount(FRAME, 6, "+y", 0.045),
    )
    head = motor.assembly(
        "top_end",
        "Cylinder head and gas exchange",
        "Nắp máy và trao đổi khí",
        (1.496, -0.113, 0.711),
        "gasket compression",
    )
    head.part(
        "head",
        "Cylinder head and valve seats",
        "Nắp máy và đế xupáp",
        "aluminium and steel",
        17.85,
        (1.496, -0.113, 0.701),
        (0.276, 0.451, 0.118),
        Mount(FRAME, 10),
    )
    head.part(
        "cam_cover",
        "Cam cover",
        "Nắp trục cam",
        "reinforced polyamide",
        1.82,
        (1.496, -0.113, 0.787),
        (0.271, 0.45, 0.044),
        Mount(SMALL, 8),
    )
    head.part(
        "gasket",
        "Head gasket",
        "Gioăng nắp máy",
        "multi-layer steel",
        0.28,
        (1.496, -0.113, 0.642),
        (0.273, 0.443, 0.002),
        "compressed by cylinder head",
    )
    for code, name, vi, x in (("in", "Intake", "nạp", 1.421), ("ex", "Exhaust", "xả", 1.571)):
        head.part(
            f"cam_{code}",
            f"{name} camshaft",
            f"Trục cam {vi}",
            "steel",
            2.58,
            (x, -0.113, 0.744),
            (0.041, 0.407, 0.041),
            "integral cam carrier journals",
        )
    for i in range(1, 5):
        y = round(-0.113 + (i - 2.5) * 0.098, 3)
        group = motor.assembly(
            f"cylinder_{i}",
            f"Cylinder {i}",
            f"Xi lanh {i}",
            (1.496, y, 0.552),
            "bore guided sliding fit",
        )
        z = 0.586 if i in (1, 4) else 0.499
        group.part(
            f"piston_{i}",
            f"Piston and rings {i}",
            f"Pít tông và xéc măng {i}",
            "aluminium and steel",
            0.461,
            (1.496, y, z),
            (0.081, 0.081, 0.049),
            "oil film and ring tension",
        )
        group.part(
            f"rod_piston_{i}",
            f"Connecting rod {i}",
            f"Thanh truyền {i}",
            "steel",
            0.643,
            (1.496, y, z - 0.072),
            (0.045, 0.027, 0.143),
            Mount(BOLT, 2, "-z"),
        )
        group.part(
            f"pin_{i}",
            f"Wrist pin {i}",
            f"Chốt pít tông {i}",
            "steel",
            0.116,
            (1.496, y, z - 0.008),
            (0.021, 0.061, 0.021),
            "shrink fit",
        )
        group.part(
            f"plug_{i}",
            f"Spark plug {i}",
            f"Bugi {i}",
            "steel and ceramic",
            0.052,
            (1.496, y, 0.689),
            (0.021, 0.021, 0.084),
            "integral threaded shell",
        )
        group.part(
            f"coil_{i}",
            f"Ignition coil {i}",
            f"Cuộn đánh lửa {i}",
            "copper and resin",
            0.218,
            (1.496, y, 0.757),
            (0.042, 0.044, 0.078),
            Mount(SMALL, 1),
        )
        group.part(
            f"injector_{i}",
            f"Fuel injector {i}",
            f"Kim phun {i}",
            "stainless steel",
            0.172,
            (1.304, y, 0.683),
            (0.055, 0.029, 0.026),
            "fuel rail spring socket",
        )
        for suffix, name, vi, x in (("in", "Intake", "nạp", 1.452), ("ex", "Exhaust", "xả", 1.54)):
            for j, dy in enumerate((-0.019, 0.019), 1):
                group.part(
                    f"valve_{suffix}_{i}_{j}",
                    f"{name} valve and spring {i}.{j}",
                    f"Xupáp {vi} và lò xo {i}.{j}",
                    "steel",
                    0.157,
                    (x, round(y + dy, 3), 0.68),
                    (0.029, 0.029, 0.088),
                    "spring preload and split locks",
                )
    intake = motor.assembly(
        "induction", "Air intake", "Đường nạp", (1.235, -0.145, 0.656), "elastomer boot coupling"
    )
    intake.part(
        "airbox",
        "Filter box and intake duct",
        "Hộp lọc và ống hút",
        "polypropylene",
        4.65,
        (1.411, -0.504, 0.688),
        (0.373, 0.204, 0.171),
        Mount(SMALL, 3),
    )
    intake.part(
        "manifold",
        "Inlet manifold and throttle",
        "Ống góp nạp và bướm ga",
        "polyamide and aluminium",
        5.06,
        (1.257, -0.113, 0.652),
        (0.142, 0.443, 0.174),
        Mount(NUT, 5, "-x"),
    )
    intake.part(
        "ecm",
        "Engine control module",
        "Hộp điều khiển động cơ",
        "aluminium and PCB",
        1.06,
        (1.088, -0.565, 0.694),
        (0.129, 0.163, 0.048),
        Mount(SMALL, 3),
    )
    mounts = motor.assembly(
        "power_mounts",
        "Engine support",
        "Giá đỡ động cơ",
        (1.48, -0.41, 0.461),
        "vibration isolated",
    )
    mounts.part(
        "engine_mount",
        "Timing end mount",
        "Chân máy phía xích cam",
        "steel and rubber",
        3.74,
        (1.496, -0.471, 0.48),
        (0.178, 0.105, 0.114),
        Mount(FRAME, 3),
    )
    mounts.part(
        "torque_strut",
        "Torque reaction mount",
        "Chân chống xoắn",
        "aluminium and rubber",
        2.61,
        (1.204, -0.152, 0.319),
        (0.234, 0.075, 0.072),
        Mount(FRAME, 2, "-z"),
    )


def automatic(bom: Inventory) -> None:
    gearbox = bom.system(
        "transmission",
        "Six-speed automatic",
        "Hộp số tự động sáu cấp",
        (1.493, 0.347, 0.468),
        "dowel located bellhousing",
    )
    case = gearbox.assembly(
        "at_case",
        "Converter and casing",
        "Bộ biến mô và vỏ hộp số",
        (1.493, 0.347, 0.468),
        "machined mating flange",
    )
    case.part(
        "bell",
        "Transaxle housing",
        "Vỏ hộp số ngang",
        "cast aluminium",
        15.68,
        (1.496, 0.363, 0.491),
        (0.395, 0.404, 0.349),
        Mount(FRAME, 7, "+y", 0.135),
    )
    case.part(
        "converter",
        "Torque converter and lockup clutch",
        "Biến mô và ly hợp khóa",
        "steel",
        11.21,
        (1.496, 0.211, 0.438),
        (0.276, 0.089, 0.276),
        Mount(BOLT, 4, "-y", 0.108),
    )
    case.part(
        "at_mount",
        "Transmission mount",
        "Chân hộp số",
        "steel and rubber",
        3.23,
        (1.489, 0.605, 0.478),
        (0.165, 0.071, 0.089),
        Mount(FRAME, 3),
    )
    gears = gearbox.assembly(
        "at_gears",
        "Planetary train",
        "Bộ truyền hành tinh",
        (1.496, 0.399, 0.505),
        "coaxial bearings",
    )
    gears.part(
        "input_shaft",
        "Turbine shaft",
        "Trục tua bin",
        "steel",
        3.72,
        (1.496, 0.401, 0.511),
        (0.049, 0.296, 0.049),
        "splined coupling",
    )
    for i, y in enumerate((0.301, 0.397, 0.493), 1):
        gears.part(
            f"planet_{i}",
            f"Planetary set {i}",
            f"Bộ bánh răng hành tinh {i}",
            "hardened steel",
            4.92,
            (1.496, y, 0.511),
            (0.16, 0.057, 0.16),
            "needle bearing fit",
        )
        gears.part(
            f"clutch_{i}",
            f"Wet clutch pack {i}",
            f"Bộ ly hợp ướt {i}",
            "steel and friction lining",
            2.57,
            (1.496, y + 0.043, 0.511),
            (0.157, 0.027, 0.157),
            "splined clutch drum",
        )
    control = gearbox.assembly(
        "at_control",
        "Hydraulic and shift controls",
        "Điều khiển thủy lực và chuyển số",
        (1.539, 0.387, 0.368),
        "sealed fluid galleries",
    )
    control.part(
        "valve_body",
        "Valve body and oil pump",
        "Thân van và bơm dầu",
        "aluminium and steel",
        6.86,
        (1.57, 0.389, 0.354),
        (0.208, 0.304, 0.058),
        Mount(BOLT, 6, "-z"),
    )
    control.part(
        "at_fluid",
        "Transmission fluid fill",
        "Dầu hộp số",
        "AT fluid",
        5.86,
        (1.516, 0.388, 0.318),
        (0.291, 0.31, 0.078),
        "contained in transmission circuit",
    )
    control.part(
        "tcu",
        "Transmission controller",
        "Hộp điều khiển hộp số",
        "aluminium and PCB",
        0.92,
        (1.502, 0.377, 0.683),
        (0.191, 0.151, 0.036),
        Mount(SMALL, 3),
    )
    control.part(
        "selector",
        "Park, reverse, neutral and drive selector",
        "Cụm cần chọn P R N D",
        "polymer and steel",
        1.45,
        (0.323, 0, 0.556),
        (0.184, 0.117, 0.172),
        Mount(BOLT, 4),
    )


def fuel_exhaust(bom: Inventory) -> None:
    fuel = bom.system(
        "fuel",
        "Fuel storage and delivery",
        "Nhiên liệu",
        (-0.847, 0.043, 0.376),
        "captive tank cradle",
    )
    tank = fuel.assembly(
        "fuel_storage",
        "Fuel storage",
        "Bình chứa nhiên liệu",
        (-0.86, 0.02, 0.34),
        "under-seat cradle",
    )
    tank.part(
        "tank",
        "Baffled fuel tank",
        "Bình nhiên liệu có vách ngăn",
        "multi-layer HDPE",
        9.34,
        (-0.85, 0.02, 0.352),
        (0.446, 1.116, 0.179),
        Mount(FRAME, 4, "-z"),
    )
    tank.part(
        "petrol",
        "Gasoline fill, 45 L",
        "Xăng 45 lít",
        "gasoline",
        33.3,
        (-0.85, 0.02, 0.34),
        (0.369, 0.967, 0.126),
        "contained in tank",
    )
    tank.part(
        "filler",
        "Filler neck, cap and vent",
        "Ống nạp, nắp và thông hơi",
        "polyethylene",
        2.3,
        (-1.254, 0.594, 0.606),
        (0.613, 0.105, 0.188),
        Mount(SMALL, 2, "+y"),
    )
    tank.part(
        "pump",
        "Pump and pressure filter",
        "Bơm và lọc nhiên liệu",
        "polymer and steel",
        1.67,
        (-0.853, 0.187, 0.363),
        (0.104, 0.104, 0.166),
        "bayonet lock ring",
    )
    rail = fuel.assembly(
        "fuel_feed",
        "Fuel delivery",
        "Đường cấp xăng",
        (0.231, 0.223, 0.271),
        "crimped fluid unions",
    )
    rail.part(
        "fuel_pipe",
        "Fuel supply line",
        "Ống cấp nhiên liệu",
        "polyamide and steel",
        1.44,
        (0.229, 0.217, 0.231),
        (2.21, 0.022, 0.018),
        Mount(CLIP, 7, "-z"),
    )
    rail.part(
        "fuel_rail",
        "Injector supply rail",
        "Ống phân phối xăng",
        "steel",
        1.26,
        (1.256, -0.113, 0.713),
        (0.034, 0.416, 0.038),
        Mount(SMALL, 2),
    )
    exhaust = bom.system(
        "exhaust",
        "Exhaust",
        "Hệ thống xả",
        (0, -0.177, 0.196),
        "flex joint and elastomer suspension",
    )
    front = exhaust.assembly(
        "hot_end",
        "Manifold and catalyst",
        "Ống góp và xúc tác",
        (1.711, -0.151, 0.492),
        "gasketed manifold flange",
    )
    front.part(
        "hot_manifold",
        "Exhaust manifold",
        "Ống góp xả",
        "cast iron",
        6.72,
        (1.706, -0.113, 0.593),
        (0.137, 0.404, 0.245),
        Mount(NUT, 8, "+x"),
    )
    front.part(
        "catalyst",
        "Catalytic converter",
        "Bộ xúc tác khí thải",
        "steel and ceramic",
        5.63,
        (1.735, -0.171, 0.351),
        (0.153, 0.136, 0.233),
        "welded collector",
    )
    rear = exhaust.assembly(
        "cold_end",
        "Pipe and silencers",
        "Ống và bầu giảm thanh",
        (-0.443, -0.149, 0.191),
        "elastomer hanger loops",
    )
    rear.part(
        "tailpipe",
        "Exhaust pipe with flexible coupling",
        "Ống xả có khớp mềm",
        "stainless steel",
        5.43,
        (0.102, -0.159, 0.191),
        (3.275, 0.054, 0.054),
        "welded flex bellow",
    )
    rear.part(
        "silencer",
        "Rear silencer and outlet",
        "Bầu giảm thanh và đầu ra",
        "stainless steel",
        8.33,
        (-1.864, -0.321, 0.215),
        (0.684, 0.271, 0.117),
        "welded pipe joint",
    )
    rear.part(
        "heat_shield",
        "Tunnel heat shield",
        "Tấm cách nhiệt hầm giữa",
        "aluminium",
        1.58,
        (-0.12, -0.158, 0.228),
        (2.781, 0.182, 0.007),
        Mount(NUT, 6, "-z"),
    )


def cooling(bom: Inventory) -> None:
    loop = bom.system("cooling", "Cooling", "Làm mát", (1.891, 0, 0.572), "rubber radiator seats")
    pack = loop.assembly(
        "radiator_pack", "Radiator pack", "Cụm két nước", (1.942, 0, 0.56), "isolated upper stay"
    )
    pack.part(
        "radiator",
        "Radiator with transmission cooler",
        "Két nước có bộ làm mát dầu hộp số",
        "aluminium",
        5.19,
        (1.978, 0, 0.564),
        (0.049, 1.048, 0.446),
        Mount(BOLT, 4, "+x"),
    )
    pack.part(
        "fan",
        "Cooling fan and shroud",
        "Quạt làm mát và khung",
        "polyamide and copper",
        3.42,
        (1.889, 0, 0.566),
        (0.102, 0.882, 0.426),
        Mount(SMALL, 4, "-x"),
    )
    circuit = loop.assembly(
        "coolant_loop",
        "Coolant circuit",
        "Mạch nước làm mát",
        (1.666, -0.361, 0.534),
        "sealed hose couplings",
    )
    circuit.part(
        "water_pump",
        "Water pump and thermostat",
        "Bơm nước và van hằng nhiệt",
        "aluminium and steel",
        2.83,
        (1.616, -0.443, 0.536),
        (0.116, 0.098, 0.117),
        Mount(BOLT, 3, "-y"),
    )
    circuit.part(
        "expansion",
        "Expansion reservoir",
        "Bình nước phụ",
        "polypropylene",
        0.84,
        (1.802, 0.521, 0.693),
        (0.163, 0.154, 0.157),
        Mount(SMALL, 2),
    )
    circuit.part(
        "hose_upper",
        "Upper hose",
        "Ống nước trên",
        "EPDM",
        0.573,
        (1.824, 0.213, 0.728),
        (0.319, 0.034, 0.034),
        "crimped ends",
    )
    circuit.part(
        "hose_lower",
        "Lower hose",
        "Ống nước dưới",
        "EPDM",
        0.542,
        (1.824, -0.216, 0.39),
        (0.319, 0.034, 0.034),
        "crimped ends",
    )
    circuit.part(
        "coolant",
        "Coolant charge",
        "Dung dịch làm mát",
        "water and glycol",
        7.13,
        (1.978, 0, 0.564),
        (0.038, 0.959, 0.391),
        "contained in water jackets and radiator",
    )
