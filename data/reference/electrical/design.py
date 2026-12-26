"""Finite reference inventories. All lengths and ratings are project design inputs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Supply:
    rail: str
    name: str
    vi: str
    voltage_v: float
    capacity_a: float
    feeder_m: float


@dataclass(frozen=True)
class Load:
    key: str
    kind: str
    name: str
    vi: str
    current_a: float
    route_m: float  # cut length per conductor between the panel and this load
    signal: str
    signal_vi: str
    unit: str


@dataclass(frozen=True)
class Branch:
    key: str
    rail: str
    name: str
    vi: str
    fuse_a: float
    area_mm2: float
    loads: tuple[Load, ...]
    relay_a: float | None = None


@dataclass(frozen=True)
class Bus:
    key: str
    protocol: str
    name: str
    vi: str
    members: tuple[str, ...]
    lengths_m: tuple[float, ...]  # in order between neighbouring connector pairs


@dataclass(frozen=True)
class Design:
    vehicle: str
    supplies: tuple[Supply, ...]
    branches: tuple[Branch, ...]
    networks: tuple[Bus, ...]


# Data-only, locally current-limited transceivers. No frame IDs, encoders or vehicle I/O.
LINES = {
    "CAN": {"CAN_H": "yellow", "CAN_L": "green"},
    "LIN": {"LIN": "violet"},
    "Automotive Ethernet": {"ETH_P": "blue", "ETH_N": "white"},
}


def sedan() -> Design:
    supplies = (
        Supply("a", "Main 12 V pack", "Ắc quy 12 V chính", 13.6, 135, 0.48),
        Supply("b", "Reserve 12 V pack", "Ắc quy 12 V dự phòng", 12.8, 50, 0.46),
    )
    branches = (
        Branch(
            "primary",
            "a",
            "Primary compute",
            "Máy tính chính",
            10,
            2.5,
            (
                Load(
                    "compute_a",
                    "ECU",
                    "Motion computer A",
                    "Máy tính điều khiển A",
                    6.4,
                    2.48,
                    "Cycle time",
                    "Thời gian chu kỳ",
                    "ms",
                ),
            ),
        ),
        Branch(
            "standby",
            "b",
            "Reserve compute",
            "Máy tính dự phòng",
            5,
            1.5,
            (
                Load(
                    "compute_b",
                    "ECU",
                    "Fallback computer B",
                    "Máy tính dự phòng B",
                    2.8,
                    2.38,
                    "Heartbeat",
                    "Nhịp hoạt động",
                    "Hz",
                ),
            ),
        ),
        Branch(
            "steer_a",
            "a",
            "Main steering",
            "Lái chính",
            30,
            6,
            (
                Load(
                    "eps_a",
                    "Actuator",
                    "Steering motor A",
                    "Mô tơ lái A",
                    21,
                    1.75,
                    "Shaft angle",
                    "Góc trục",
                    "deg",
                ),
            ),
        ),
        Branch(
            "steer_b",
            "b",
            "Reserve steering",
            "Lái dự phòng",
            20,
            6,
            (
                Load(
                    "eps_b",
                    "Actuator",
                    "Steering motor B",
                    "Mô tơ lái B",
                    13,
                    4.68,
                    "Shaft angle",
                    "Góc trục",
                    "deg",
                ),
            ),
        ),
        Branch(
            "stop_a",
            "a",
            "Main braking",
            "Phanh chính",
            25,
            4,
            (
                Load(
                    "brake_a",
                    "Actuator",
                    "Brake boost A",
                    "Trợ lực phanh A",
                    17,
                    1.72,
                    "Brake pressure",
                    "Áp suất phanh",
                    "kPa",
                ),
            ),
        ),
        Branch(
            "stop_b",
            "b",
            "Reserve braking",
            "Phanh dự phòng",
            20,
            6,
            (
                Load(
                    "brake_b",
                    "Actuator",
                    "Brake boost B",
                    "Trợ lực phanh B",
                    12,
                    4.92,
                    "Brake pressure",
                    "Áp suất phanh",
                    "kPa",
                ),
            ),
        ),
        Branch(
            "vision",
            "a",
            "Perception",
            "Cảm nhận môi trường",
            7.5,
            1.5,
            (
                Load(
                    "camera",
                    "Sensor",
                    "Forward camera",
                    "Camera trước",
                    0.8,
                    2.45,
                    "Exposure",
                    "Thời gian phơi sáng",
                    "ms",
                ),
                Load(
                    "lidar",
                    "Sensor",
                    "Roof lidar",
                    "Lidar trên nóc",
                    2,
                    3.41,
                    "Nearest range",
                    "Khoảng cách gần nhất",
                    "m",
                ),
                Load(
                    "radar",
                    "Sensor",
                    "Front radar",
                    "Radar trước",
                    0.85,
                    2.08,
                    "Relative speed",
                    "Tốc độ tương đối",
                    "m/s",
                ),
                Load(
                    "gnss",
                    "Sensor",
                    "GNSS receiver",
                    "Bộ thu GNSS",
                    0.3,
                    3.77,
                    "Fix age",
                    "Tuổi bản tin định vị",
                    "ms",
                ),
            ),
        ),
        Branch(
            "rotation",
            "a",
            "Wheel speeds A",
            "Tốc độ bánh xe A",
            2,
            0.5,
            (
                Load(
                    "speed_fl",
                    "Sensor",
                    "Left front wheel",
                    "Bánh trước trái",
                    0.12,
                    1.58,
                    "Wheel speed",
                    "Tốc độ bánh xe",
                    "rpm",
                ),
                Load(
                    "speed_rr",
                    "Sensor",
                    "Right rear wheel",
                    "Bánh sau phải",
                    0.12,
                    5.35,
                    "Wheel speed",
                    "Tốc độ bánh xe",
                    "rpm",
                ),
            ),
        ),
        Branch(
            "inertial",
            "b",
            "Reserve odometry",
            "Đo chuyển động dự phòng",
            2,
            0.5,
            (
                Load(
                    "speed_fr",
                    "Sensor",
                    "Right front wheel",
                    "Bánh trước phải",
                    0.12,
                    4.64,
                    "Wheel speed",
                    "Tốc độ bánh xe",
                    "rpm",
                ),
                Load(
                    "speed_rl",
                    "Sensor",
                    "Left rear wheel",
                    "Bánh sau trái",
                    0.12,
                    2.42,
                    "Wheel speed",
                    "Tốc độ bánh xe",
                    "rpm",
                ),
                Load(
                    "imu",
                    "Sensor",
                    "Inertial unit",
                    "Bộ đo quán tính",
                    0.25,
                    2.86,
                    "Yaw rate",
                    "Tốc độ quay thân xe",
                    "deg/s",
                ),
            ),
        ),
        Branch(
            "body",
            "a",
            "Body electronics",
            "Điện thân xe",
            5,
            1,
            (
                Load(
                    "bcm",
                    "ECU",
                    "Body controller",
                    "Bộ điều khiển thân xe",
                    0.6,
                    2.18,
                    "Interior temperature",
                    "Nhiệt độ khoang xe",
                    "°C",
                ),
                Load(
                    "regulator",
                    "ECU",
                    "Supply supervisor",
                    "Bộ giám sát nguồn",
                    0.2,
                    1.66,
                    "Pack voltage",
                    "Điện áp ắc quy",
                    "V",
                ),
                Load(
                    "display",
                    "Actuator",
                    "Cabin display",
                    "Màn hình khoang xe",
                    1.45,
                    2.23,
                    "Brightness",
                    "Độ sáng",
                    "%",
                ),
            ),
        ),
        Branch(
            "restraints",
            "b",
            "Restraints",
            "Bảo vệ người ngồi",
            2,
            0.5,
            (
                Load(
                    "srs",
                    "ECU",
                    "Restraint monitor",
                    "Bộ giám sát an toàn",
                    0.37,
                    2.71,
                    "Self-check",
                    "Tự kiểm tra",
                    "state",
                ),
            ),
        ),
        Branch(
            "light",
            "a",
            "Exterior lighting",
            "Chiếu sáng bên ngoài",
            10,
            2.5,
            (
                Load(
                    "lamp_fl",
                    "Actuator",
                    "Left headlamp",
                    "Đèn trước trái",
                    2.1,
                    1.67,
                    "Temperature",
                    "Nhiệt độ",
                    "°C",
                ),
                Load(
                    "lamp_fr",
                    "Actuator",
                    "Right headlamp",
                    "Đèn trước phải",
                    2.1,
                    2.76,
                    "Temperature",
                    "Nhiệt độ",
                    "°C",
                ),
                Load(
                    "lamp_rl",
                    "Actuator",
                    "Left tail lamp",
                    "Đèn sau trái",
                    0.7,
                    4.75,
                    "Temperature",
                    "Nhiệt độ",
                    "°C",
                ),
                Load(
                    "lamp_rr",
                    "Actuator",
                    "Right tail lamp",
                    "Đèn sau phải",
                    0.7,
                    5.84,
                    "Temperature",
                    "Nhiệt độ",
                    "°C",
                ),
            ),
        ),
        Branch(
            "engine",
            "a",
            "Powertrain control",
            "Điều khiển truyền động",
            10,
            2.5,
            (
                Load(
                    "ecm",
                    "ECU",
                    "Engine controller",
                    "Bộ điều khiển động cơ",
                    4.5,
                    1.77,
                    "Crank speed",
                    "Tốc độ trục khuỷu",
                    "rpm",
                ),
                Load(
                    "tcu",
                    "ECU",
                    "Transmission controller",
                    "Bộ điều khiển hộp số",
                    2.1,
                    1.82,
                    "Oil temperature",
                    "Nhiệt độ dầu",
                    "°C",
                ),
            ),
        ),
        Branch(
            "fuel",
            "a",
            "Fuel delivery",
            "Cấp nhiên liệu",
            10,
            2.5,
            (
                Load(
                    "pump",
                    "Actuator",
                    "Tank pump",
                    "Bơm trong bình",
                    5,
                    3.95,
                    "Fuel pressure",
                    "Áp suất nhiên liệu",
                    "kPa",
                ),
            ),
            15,
        ),
        Branch(
            "cooling",
            "a",
            "Radiator cooling",
            "Làm mát két nước",
            20,
            4,
            (
                Load(
                    "fan",
                    "Actuator",
                    "Cooling fan",
                    "Quạt làm mát",
                    12,
                    2.03,
                    "Fan speed",
                    "Tốc độ quạt",
                    "rpm",
                ),
            ),
            25,
        ),
        Branch(
            "climate",
            "a",
            "Climate control",
            "Điều hòa không khí",
            15,
            2.5,
            (
                Load(
                    "hvac_unit",
                    "Actuator",
                    "HVAC blower",
                    "Quạt gió điều hòa",
                    9,
                    2.36,
                    "Fan speed",
                    "Tốc độ quạt",
                    "rpm",
                ),
            ),
            20,
        ),
        Branch(
            "wash",
            "a",
            "Windscreen wiping",
            "Gạt mưa",
            10,
            1.5,
            (
                Load(
                    "wiper",
                    "Actuator",
                    "Wiper drive",
                    "Mô tơ gạt mưa",
                    5.5,
                    1.85,
                    "Sweep position",
                    "Góc gạt",
                    "deg",
                ),
            ),
            15,
        ),
    )
    networks = (
        Bus(
            "motion",
            "CAN",
            "Motion A",
            "Chuyển động A",
            ("speed_fl", "eps_a", "brake_a", "compute_a", "bcm", "speed_rr"),
            (1.83, 1.52, 1.98, 1.45, 3.64),
        ),
        Bus(
            "reserve",
            "CAN",
            "Motion B",
            "Chuyển động B",
            ("speed_fr", "eps_b", "brake_b", "srs", "imu", "compute_b", "speed_rl"),
            (1.75, 1.64, 2.65, 1.19, 1.63, 1.74),
        ),
        Bus(
            "propulsion",
            "CAN",
            "Powertrain",
            "Truyền động",
            ("pump", "ecm", "tcu", "fan", "regulator", "compute_a"),
            (4.52, 1.94, 1.74, 1.92, 2.34),
        ),
        Bus(
            "sensing",
            "CAN",
            "Position and range",
            "Vị trí và khoảng cách",
            ("radar", "compute_a", "gnss"),
            (2.73, 2.48),
        ),
        Bus(
            "light",
            "LIN",
            "Lamp status",
            "Trạng thái đèn",
            ("bcm", "lamp_fl", "lamp_fr", "lamp_rr", "lamp_rl"),
            (2.78, 1.95, 5.72, 1.95),
        ),
        Bus(
            "comfort",
            "LIN",
            "Cabin",
            "Khoang xe",
            ("bcm", "display", "hvac_unit", "wiper"),
            (1.86, 1.58, 1.62),
        ),
        Bus(
            "switch",
            "LIN",
            "Power switching",
            "Đóng cắt nguồn",
            ("bcm", "relay_fuel", "relay_cooling", "relay_climate", "relay_wash"),
            (2.18, 0.11, 0.11, 0.11),
        ),
        Bus(
            "vision",
            "Automotive Ethernet",
            "Camera link",
            "Kênh camera",
            ("camera", "compute_a"),
            (1.83,),
        ),
        Bus(
            "scan",
            "Automotive Ethernet",
            "Lidar link",
            "Kênh lidar",
            ("lidar", "compute_a"),
            (2.78,),
        ),
    )
    return Design("ref-sedan", supplies, branches, networks)


DESIGNS = {"ref-sedan": sedan()}
